<p align="center">
  <img src="viz/static/apple-touch-icon.png" width="72" height="72" alt="Economics logo">
</p>

# Economics

US economic data from FRED, BLS, NY Fed, and Yahoo Finance. Time series stored as CSV in git, with derived metrics and an interactive SvelteKit dashboard.

<p>
  <a href="https://github.com/fartbagxp/economics/actions/workflows/update.yml"><img src="https://img.shields.io/github/actions/workflow/status/fartbagxp/economics/update.yml?label=data%20update&style=flat-square" alt="Data Update"></a>
  <a href="https://github.com/fartbagxp/economics/actions/workflows/deploy-viz.yml"><img src="https://img.shields.io/github/actions/workflow/status/fartbagxp/economics/deploy-viz.yml?label=deploy%20viz&style=flat-square" alt="Deploy Viz"></a>
  <a href="https://github.com/fartbagxp/economics/actions/workflows/lint.yml"><img src="https://img.shields.io/github/actions/workflow/status/fartbagxp/economics/lint.yml?label=lint&style=flat-square" alt="Lint"></a>
  <a href="https://fartbagxp.github.io/economics/"><img src="https://img.shields.io/badge/dashboard-live-brightgreen?style=flat-square" alt="Live Dashboard"></a>
  <!-- DATASET-COUNT --><img src="https://img.shields.io/badge/datasets-98-blue?style=flat-square" alt="98 datasets"><!-- /DATASET-COUNT -->
</p>

- [Setup](docs/setup.md): how to run the repo
- [Collection](docs/collection.md): what data is collected and where it comes from
- [Dashboard](https://fartbagxp.github.io/economics/): interactive vizualization

<!-- ECONOMIC-DATA-START -->
## Economic Dashboard

_Last updated: 2026-12-19 21:09 UTC_

_Sparklines show the last 24 data points (monthly or annual), 52 points (weekly), or 8 points (quarterly)._

### Labor Market Overview

| Indicator                 | Trend                      | Latest    | Chg (prev) | Chg (1Y) | As of      |
| ------------------------- | -------------------------- | --------- | ---------- | -------- | ---------- |
| Unemployment Rate (U-3)   | `▃▂▁▃▃▃▅▂▅▅▆█▆▅▆▅▅▅▃▂▂▃▂▁` | 4.0%      | -0.1pp     | -0.5pp   | 2026-11-01 |
| Total Nonfarm Payrolls    | `▁▁▁▁▂▂▂▃▂▃▂▂▂▃▂▃▄▅▅▅▆▆█▇` | 159,209K  | -6K        | +760K    | 2026-11-01 |
| Labor Force Participation | `▆▇█▇▇█▆▆▅▆▇▇▆▅▄▃▃▃▁▁▂▃▃▃` | 61.8%     | -0.1pp     | -0.7pp   | 2026-11-01 |
| Initial Jobless Claims    | `█▆▂▄▄▇▆▅▆▆▄▄▄▄▄▃▃▂▅▅▂▁▃▁` | 181,000   | -14,000    | -43,000  | 2026-12-12 |
| Continued Claims          | `█▇▆▆▇▆▆▅▆▅▃▃▂▃▃▃▂▃▂▆▂▃▁▂` | 1,683,000 | +30,000    | -204,000 | 2026-12-05 |

### Unemployment Measures (U1–U6)

| Indicator                  | Trend                      | Latest | MoM    | YoY (12m) | As of      |
| -------------------------- | -------------------------- | ------ | ------ | --------- | ---------- |
| U-1: 15+ Weeks Unemployed  | `▄▂▁▁▁▂▁▂▆▄▆▆▆▆▆▆▄▆▆▄▆▆█▆` | 1.8%   | -0.1pp | +0.0pp    | 2026-11-01 |
| U-2: Job Losers            | `▅▃▃▅▃▅▅▃▅▅██▅██▅█▅▃▅▃▃▃▁` | 1.8%   | -0.1pp | -0.3pp    | 2026-11-01 |
| U-3: Official Rate         | `▃▂▁▃▃▃▅▂▅▅▆█▆▅▆▅▅▅▃▂▂▃▂▁` | 4.0%   | -0.1pp | -0.5pp    | 2026-11-01 |
| U-4: + Discouraged Workers | `▃▃▃▃▃▃▃▃▃▄▅█▄▄▄▃▄▄▃▃▃▃▃▁` | 4.2%   | -0.2pp | -0.7pp    | 2026-11-01 |
| U-5: + Marginally Attached | `▃▂▁▃▃▃▃▃▄▅▆█▅▄▅▅▅▅▄▃▃▂▃▁` | 4.9%   | -0.2pp | -0.6pp    | 2026-11-01 |
| U-6: + Part-Time Economic  | `▂▁▁▃▃▂▂▂▃▄▄█▆▄▃▃▅▄▃▃▂▁▃▁` | 7.5%   | -0.4pp | -1.2pp    | 2026-11-01 |

### Unemployment by Age

| Indicator  | Trend                      | Latest | MoM    | YoY (12m) | As of      |
| ---------- | -------------------------- | ------ | ------ | --------- | ---------- |
| Ages 16–19 | `▂▁▁▂▄▂▃▅▆▄▃█▇▃▅▃▅▅▅▁▄▅▄▃` | 13.5%  | -0.4pp | -2.8pp    | 2026-11-01 |
| Ages 20–24 | `▄▃▅▅▃▅▅▅▄██▅▅▂▃▁▃▃▂▂▂▅▃▄` | 7.7%   | +0.2pp | -0.6pp    | 2026-11-01 |
| Ages 25–54 | `▄▅▃▄▂▃▂▁▄▄▇█▄█▇▇▇▆▆▆▄▄▅▂` | 4.1%   | -0.4pp | -0.8pp    | 2026-11-01 |
| Ages 55+   | `▅▆▅▃▃▆▅▅▃▃▇▆▅▇██▅▅▂▆▅▁▂▂` | 2.8%   | +0.0pp | -0.3pp    | 2026-11-01 |

### Economy

| Indicator                          | Trend                      | Latest  | Chg (prev) | Chg (1Y) | As of      |
| ---------------------------------- | -------------------------- | ------- | ---------- | -------- | ---------- |
| GDP                                | `▁▁▁▂▂▃▃▃▃▄▄▄▅▅▅▅▆▆▆▆▆▇▇█` | $33,056 | +$493      | +$1,876  | 2026-07-01 |
| CPI (All Urban)                    | `▁▁▁▂▂▂▂▂▂▃▃▃▄▄▄▅▆▆▆▆▆▇█▇` | 337.20  | -0.28      | +12.13   | 2026-11-01 |
| Avg. Hourly Earnings (Wage Growth) | `▁▁▁▂▂▂▂▃▃▃▄▄▄▅▅▅▅▆▆▆▇▇▇█` | $38     | +$0        | +$1      | 2026-11-01 |
| Consumer Sentiment (U. Mich.)      | `█▇▅▃▂▂▄▅▄▃▃▂▂▃▃▃▂▁▂▃▂▁▁▂` | 51.50   | +3.50      | +0.50    | 2026-11-01 |
| Supply Chain Pressure (GSCPI)      | `▁▁▁▁▁▂▂▂▁▁▁▁▃▃▃▄█▇▅▅▆▆▆▅` | 1.08    | -0.16      | +1.23    | 2026-11-01 |

### Income & Poverty (Census CPS ASEC, annual)

| Indicator                    | Trend                      | Latest  | YoY (1y) | Chg (5y) | As of      |
| ---------------------------- | -------------------------- | ------- | -------- | -------- | ---------- |
| Real Median Household Income | `▂▂▂▂▂▃▂▂▁▁▁▁▁▃▄▄▅▇▆▆▅▆▇█` | $87,460 | +$2,250  | +$3,870  | 2025-01-01 |
| Official Poverty Rate        | `▃▄▄▄▄▄▅▆█▇▇▇▇▅▄▄▃▁▂▃▂▂▁▁` | 10.2%   | -0.5pp   | -1.3pp   | 2025-01-01 |

### Manufacturing (Regional Fed Surveys — ISM PMI Proxies)

| Indicator             | Trend                      | Latest | MoM    | YoY (12m) | As of      |
| --------------------- | -------------------------- | ------ | ------ | --------- | ---------- |
| Philadelphia Fed      | `▆▄▃▁▂▂▃▂▄▁▂▁▃▄▄▅▂▃▇█▆▄▃▂` | 2.30   | -4.00  | +11.10    | 2026-12-01 |
| Empire State (NY Fed) | `▄▂▄▁▂▂▁▄▅▂▄▅▃▄▄▃▅▆▄▆▇▄█▄` | 7.80   | -17.70 | -5.70     | 2026-11-01 |
| Dallas Fed            | `▆█▄▃▁▃▄▆▅▄▅▄▄▅▆▅▅▆▅▆▇▇▇▆` | 6.80   | -6.60  | +17.40    | 2026-11-01 |

### Mortgage Rates

| Indicator     | Trend                      | Latest | WoW    | YoY (52w) | As of      |
| ------------- | -------------------------- | ------ | ------ | --------- | ---------- |
| 30-Year Fixed | `▁▁▁▂▂▂▂▂▂▃▄▅▇██▇▆▆▅▇▆▆▆▆` | 7.2%   | -0.1pp | +0.9pp    | 2026-12-17 |
| 15-Year Fixed | `▁▁▂▂▂▂▁▂▂▃▄▅▆█▇▇▆▆▅▇▆▆▆▆` | 6.5%   | +0.0pp | +1.1pp    | 2026-12-17 |

### Consumer Spending by Age (BLS Consumer Expenditure Survey, annual)

| Indicator                 | Trend                      | Latest   | YoY (1y) | Chg (5y) | As of      |
| ------------------------- | -------------------------- | -------- | -------- | -------- | ---------- |
| All Consumer Units        | `▁▁▁▁▂▂▂▂▂▂▂▂▃▃▃▄▄▄▄▅▆▇▇█` | $81,905  | +$3,370  | +$20,573 | 2025-01-01 |
| Reference Person Under 25 | `▁▁▁▂▂▂▂▂▂▂▂▂▃▃▃▃▃▄▄▅▆▆▆█` | $54,136  | +$6,853  | +$16,061 | 2025-01-01 |
| Reference Person 25–34    | `▁▁▁▁▂▂▂▂▂▂▂▂▂▃▃▃▃▄▄▅▆▆▇█` | $78,579  | +$4,104  | +$20,935 | 2025-01-01 |
| Reference Person 35–44    | `▁▁▁▂▂▂▂▂▂▂▂▂▃▃▃▄▄▅▅▅▆▇▇█` | $93,650  | +$2,421  | +$19,489 | 2025-01-01 |
| Reference Person 45–54    | `▁▁▁▁▂▂▂▂▂▂▂▂▃▃▃▄▄▄▄▅▆▆▇█` | $106,658 | +$6,331  | +$31,867 | 2025-01-01 |
| Reference Person 55–64    | `▁▁▁▁▂▂▂▂▂▂▂▂▃▃▃▄▄▅▄▅▆▇▇█` | $85,442  | +$496    | +$20,524 | 2025-01-01 |
| Reference Person 65+      | `▁▁▁▁▂▂▂▂▂▃▃▃▃▄▄▅▅▅▄▅▆▇▇█` | $64,445  | +$3,013  | +$16,872 | 2025-01-01 |

### Household Credit — 90+ Day Delinquency (% of balance)

| Indicator     | Trend                      | Latest | QoQ    | YoY (4q) | As of      |
| ------------- | -------------------------- | ------ | ------ | -------- | ---------- |
| Credit Cards  | `▃▄▃▂▁▂▁▁▁▁▁▃▃▄▅▅▅▆▆▇▇█▇▇` | 12.9%  | -0.0pp | +0.5pp   | 2026-09-01 |
| Auto Loans    | `▄▄▃▂▁▁▁▁▁▁▁▁▂▃▃▄▄▅▅▅▆▇▇█` | 5.7%   | +0.2pp | +0.6pp   | 2026-09-01 |
| Student Loans | `▅▄▄▄▄▃▃▃▁▁▁▁▁▁▁▁▁▅▇▆▇▇▇█` | 10.9%  | +0.3pp | +1.6pp   | 2026-09-01 |
| Mortgages     | `▃▃▁▁▁▁▂▁▁▁▁▂▂▃▂▄▄▅▅▅▆▇▆█` | 1.1%   | +0.1pp | +0.3pp   | 2026-09-01 |
| HELOC         | `▇█▆▆▄▄▅▇▅▄▃▄▃▂▁▁▂▅▅▄▄▆▆▅` | 0.8%   | -0.1pp | +0.1pp   | 2026-09-01 |
| All Debt      | `▄▄▃▂▂▂▂▁▁▁▁▁▂▂▂▃▃▆▆▆▇█▇▇` | 3.3%   | -0.1pp | +0.3pp   | 2026-09-01 |
<!-- ECONOMIC-DATA-END -->
