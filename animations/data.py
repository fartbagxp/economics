"""Loading helpers shared by the animations.

Reads the parent repo's data/raw CSVs directly; this project never collects
data itself. Run `uv run python main.py --source fred` from the repo root to
refresh them.
"""

from datetime import date
from pathlib import Path

import polars as pl

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

# A month belongs to the president who was in office for most of it, so a
# term starts the month after the Jan 20 inauguration. Earlier presidents
# are not split out: the animations draw them as one grey backdrop.
TERMS = [
    ("trump1", "Trump (1st term)", date(2017, 2, 1)),
    ("biden", "Biden", date(2021, 2, 1)),
    ("trump2", "Trump (2nd term)", date(2025, 2, 1)),
]


def load_series(series_id: str) -> pl.DataFrame:
    """Load one tidy raw CSV as (date, <series_id>), dropping NaN months."""
    return (
        pl.read_csv(RAW_DIR / f"{series_id}.csv", try_parse_dates=True)
        .with_columns(pl.col("date").cast(pl.Date))
        .filter(pl.col("value").is_not_nan())
        .rename({"value": series_id})
    )


def add_recession_window(df: pl.DataFrame, months_after: int = 24) -> pl.DataFrame:
    """Flag months in an NBER recession or within `months_after` of its trough.

    USREC is 1 from the month after the peak through the trough month. The
    trough is the last 1 before a 0, so the window is every USREC month plus
    the `months_after` months that follow each trough.
    """
    rec = load_series("usrec").sort("date")
    month_idx = pl.col("date").dt.year() * 12 + pl.col("date").dt.month()
    troughs = (
        rec.filter((pl.col("usrec") == 1) & (pl.col("usrec").shift(-1) == 0))
        .select(month_idx.alias("trough"))
        .get_column("trough")
        .to_list()
    )
    in_window = pl.lit(False)
    for t in troughs:
        in_window = in_window | month_idx.is_between(t + 1, t + months_after)
    return (
        df.join(rec, on="date", how="left")
        .with_columns(
            ((pl.col("usrec") == 1) | in_window)
            .fill_null(False)
            .alias("recession_window")
        )
        .drop("usrec")
    )


def add_term(df: pl.DataFrame) -> pl.DataFrame:
    """Tag each month with the TERMS key it falls in, or "earlier"."""
    expr = pl.lit("earlier")
    for key, _, start in TERMS:
        expr = pl.when(pl.col("date") >= start).then(pl.lit(key)).otherwise(expr)
    return df.with_columns(expr.alias("term"))
