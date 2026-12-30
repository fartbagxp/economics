import json
import os
import time
from datetime import timedelta
from pathlib import Path

import polars as pl
from fredapi import Fred

# High-frequency series where full history is more resolution than a line chart
# needs: keep every observation from the last 5 years, and only the first
# observation of each month before that.
SPARSE_SERIES = {"MORTGAGE30US", "MORTGAGE15US", "GASREGW", "GASDESW"}

# FRED allows 120 requests a minute and a full run makes two per series, so a
# fast run can hit the limit. The waits add up to two minutes, long enough for
# the window to clear.
RATE_LIMIT_WAITS = (20, 40, 60)


def with_rate_limit_retry(fetch, *args, **kwargs):
    """Call a fredapi method, waiting and retrying when FRED rate limits it."""
    for wait in RATE_LIMIT_WAITS:
        try:
            return fetch(*args, **kwargs)
        except ValueError as e:
            # fredapi raises every API error as a bare ValueError carrying
            # FRED's message, so the text is the only way to spot a rate limit.
            if "too many requests" not in str(e).lower():
                raise
            print(f"⏳ FRED rate limit reached, retrying in {wait}s...")
            time.sleep(wait)
    return fetch(*args, **kwargs)


def thin_history(df: pl.DataFrame, recent_years: int = 5) -> pl.DataFrame:
    """Downsample old history to monthly while keeping recent data at full resolution."""
    cutoff = df["date"].max() - timedelta(days=recent_years * 365)
    older = (
        df.filter(pl.col("date") < cutoff)
        .group_by(pl.col("date").dt.strftime("%Y-%m").alias("ym"), maintain_order=True)
        .first()
        .select(["date", "value"])
    )
    recent = df.filter(pl.col("date") >= cutoff)
    return pl.concat([older, recent])


class FredCollector:
    """Collector for FRED economic data."""

    def __init__(self, api_key: str, output_dir: str = "data/raw"):
        self.client = Fred(api_key=api_key)
        # With FRED_API_URL set through a credential proxy URL, requests go through
        # creds-proxy and FRED_API_TOKEN holds a proxy token, not the real FRED key. The proxy
        # swaps the token for the real key, so the key never reaches this machine.
        if root_url := os.environ.get("FRED_API_URL"):
            self.client.root_url = root_url.rstrip("/")
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_file = self.output_dir.parent / "metadata.json"

    def get_series_metadata(self, series_id: str):
        """Fetch metadata for a series from FRED."""
        info = with_rate_limit_retry(self.client.get_series_info, series_id)
        last_updated = info.get("last_updated", "")
        if hasattr(last_updated, "isoformat"):
            last_updated = last_updated.isoformat()
        return {
            "title": info.get("title", ""),
            "units": info.get("units", "Value"),
            "frequency": info.get("frequency", ""),
            "seasonal_adjustment": info.get("seasonal_adjustment", ""),
            "last_updated": str(last_updated) if last_updated else "",
            "source": "FRED, Federal Reserve Bank of St. Louis",
            "source_url": f"https://fred.stlouisfed.org/series/{series_id.upper()}",
        }

    def save_metadata(self, series_id: str, metadata: dict):
        """Save or update metadata for a series."""
        if self.metadata_file.exists():
            with open(self.metadata_file, "r") as f:
                all_metadata = json.load(f)
        else:
            all_metadata = {}

        all_metadata[series_id.lower()] = metadata

        with open(self.metadata_file, "w") as f:
            json.dump(all_metadata, f, indent=2)
            f.write("\n")

    def collect_series(self, series_id: str, name: str, start_date=None):
        """Collect a single series from FRED."""
        print(f"📊 Fetching {name} ({series_id})...")
        data = with_rate_limit_retry(
            self.client.get_series, series_id, observation_start=start_date
        )

        # Fetch and save metadata
        try:
            metadata = self.get_series_metadata(series_id)
            self.save_metadata(series_id, metadata)
        except (ValueError, OSError, SyntaxError) as e:
            # fredapi wraps bad responses as ValueError, network/urllib failures
            # as OSError, and malformed XML as SyntaxError. Metadata is a
            # nice-to-have — it shouldn't block saving the series data itself.
            print(f"⚠️  Could not fetch metadata: {e}")

        df = pl.DataFrame({"date": data.index.to_list(), "value": data.to_list()})

        if series_id.upper() in SPARSE_SERIES:
            df = thin_history(df)

        filename = f"{series_id.lower()}.csv"
        filepath = self.output_dir / filename
        df.write_csv(filepath)
        print(
            f"✅ Saved {filename} ({len(df)} rows, {df['date'].min()} to {df['date'].max()})"
        )
        return df

    def collect_all(self):
        """Collect all available economic indicators."""
        series_map = {
            "CPIAUCSL": "CPI - All Urban Consumers",
            "CPILFESL": "CPI Less Food and Energy (Core CPI)",
            "PCEPI": "PCE Price Index",
            "PCEPILFE": "PCE Excluding Food and Energy (Core PCE)",
            "PPIFID": "PPI - Final Demand",
            "PPIFES": "PPI - Final Demand Less Foods and Energy (Core PPI)",
            "GDP": "Gross Domestic Product",
            "UMCSENT": "Consumer Confidence (U. Michigan)",
            "UNRATE": "Unemployment Rate",
            "CIVPART": "Labor Force Participation Rate",
            "U6RATE": "Total Unemployed + Marginally Attached + Part Time (U-6)",
            "U5RATE": "Total Unemployed + Discouraged + Marginally Attached (U-5)",
            "U4RATE": "Total Unemployed + Discouraged Workers (U-4)",
            "U2RATE": "Unemployment Rate - Job Losers (U-2)",
            "U1RATE": "Unemployed 15 Weeks and Over (U-1)",
            "LNS14000012": "Unemployment Rate - 16-19 Yrs.",
            "LNS14000036": "Unemployment Rate - 20-24 Yrs.",
            "LNS14000089": "Unemployment Rate - 25-34 Yrs.",
            "LNS14024230": "Unemployment Rate - 55 Yrs. & Over",
            "ICSA": "Initial Claims",
            "CCSA": "Continued Claims",
            "UEMP27OV": "Civilians Unemployed for 27 Weeks and Over",
            "LNS13025703": "Long-Term Unemployed (27+ Weeks) as Percent of Total Unemployed",
            "JTSHIR": "Job Openings and Labor Turnover: Hires Rate",
            "JTSLDR": "Job Openings and Labor Turnover: Layoffs and Discharges Rate",
            "JTSQUR": "Job Openings and Labor Turnover: Quits Rate",
            "JTSHIL": "Job Openings and Labor Turnover: Hires Level",
            "JTSLDL": "Job Openings and Labor Turnover: Layoffs and Discharges Level",
            "JTSQUL": "Job Openings and Labor Turnover: Quits Level",
            "LNS11300001": "Labor Force Participation Rate - Men",
            "LNS11300002": "Labor Force Participation Rate - Women",
            "LNS11327659": "Labor Force Participation Rate - Less Than High School Diploma, 25+",
            "LNS11327660": "Labor Force Participation Rate - High School Graduates No College, 25+",
            "LNS11327689": "Labor Force Participation Rate - Some College or Associate Degree, 25+",
            "LNS11327662": "Labor Force Participation Rate - Bachelor's Degree and Higher, 25+",
            "PI": "Personal Income",
            "W875RX1": "Real Personal Income Excluding Current Transfer Receipts",
            "DSPI": "Disposable Personal Income",
            "PCE": "Personal Consumption Expenditures",
            "PSAVE": "Personal Saving",
            "PSAVERT": "Personal Saving Rate",
            "CES0500000003": "Average Hourly Earnings, Total Private",
            # Census CPS ASEC, annual, in constant dollars of the latest data year
            "MEHOINUSA672N": "Real Median Household Income in the United States",
            "MICH": "University of Michigan: Inflation Expectation (1-Year)",
            "T5YIE": "5-Year Breakeven Inflation Rate",
            "T10YIE": "10-Year Breakeven Inflation Rate",
            # Household Debt
            "HHMSDODNS": "Home Mortgages; Liability, Level",
            "REVOLSL": "Revolving Consumer Credit (Credit Cards)",
            "SLOAS": "Student Loans Owned and Securitized",
            "MVLOAS": "Motor Vehicle Loans Owned and Securitized",
            "NONREVSL": "Nonrevolving Consumer Credit (Auto + Student)",
            # Government Debt — quarterly, end of period. Reaches back to 1966,
            # covering the years before Treasury's daily Debt to the Penny series
            # starts (1993) and lining up with the quarterly DFA wealth levels.
            "GFDEBTN": "Federal Debt: Total Public Debt",
            # Energy
            "DCOILBRENTEU": "Crude Oil Prices: Brent - Europe",
            "GASREGW": "US Regular Gasoline Retail Price",
            "GASDESW": "US Diesel Retail Price",
            # Fed Funds & Treasury Rates
            "FEDFUNDS": "Federal Funds Effective Rate",
            "GS2": "2-Year Treasury Constant Maturity Rate",
            "GS10": "10-Year Treasury Constant Maturity Rate",
            "GS20": "20-Year Treasury Constant Maturity Rate",
            "GS30": "30-Year Treasury Constant Maturity Rate",
            "DFEDTARU": "Federal Funds Target Range - Upper Limit",
            "DFEDTARL": "Federal Funds Target Range - Lower Limit",
            # Mortgage Rates (Freddie Mac Primary Mortgage Market Survey, weekly)
            "MORTGAGE30US": "30-Year Fixed Rate Mortgage Average",
            "MORTGAGE15US": "15-Year Fixed Rate Mortgage Average",
            # Regional Fed Manufacturing Surveys (ISM PMI proxies; ISM's own
            # PMI series was pulled from FRED in 2016 and is no longer
            # freely redistributable)
            "GACDFSA066MSFRBPHI": "Philadelphia Fed Manufacturing: Current General Activity",
            "GACDISA066MSFRBNY": "Empire State (NY Fed) Manufacturing: Current General Business Conditions",
            "BACTSAMFRBDAL": "Dallas Fed Manufacturing: Current General Business Activity",
        }

        for series_id, name in series_map.items():
            try:
                self.collect_series(series_id, name)
            except (ValueError, OSError, SyntaxError, pl.exceptions.PolarsError) as e:
                print(f"❌ Error fetching {series_id}: {e}")
