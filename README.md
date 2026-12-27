# Zippto Night Owl — Data Analyst (Gen AI) Project

**Business question:** Are midnight-to-4 AM grocery orders making or losing money?

This repository contains the reproducible data pipeline, SQL answers, experiment analysis, interactive Streamlit dashboard, and CFO report for the supplied Zippto Night Owl v1.1 dataset.

## Decision in one sentence

**Do not scale the current night model unchanged:** post-launch night orders contribute **-₹24.36 per order**, versus **+₹94.88** for day orders, after allocating the full night-store fixed-cost pool.

## Key verified results

| Metric | Result |
|---|---:|
| Raw order rows | 340,249 |
| Duplicate order rows removed | 3,702 |
| Test rows flagged in raw data | 917 (900 unique test rows excluded after deduplication) |
| Raw UTC timestamp rows converted to IST | 102,224 |
| Clean delivered orders, all 16 weeks | 316,981 |
| Delivered orders since launch | 173,726 |
| Night-order share since launch | 16.89% |
| Night AOV / Day AOV | ₹475.08 / ₹575.30 |
| Night CM/order / Day CM/order | -₹24.36 / +₹94.88 |
| Night repeat rate | 85.72% |
| Night refund rate / Day refund rate | 2.72% / 1.81% |
| Free-delivery night orders per assigned user | 0.747 |
| Control night orders per assigned user | 0.650 |
| Relative frequency lift | 14.85% |

Full 12-question answers and SQL snippets: [`reports/12_answers.md`](reports/12_answers.md) and [`outputs/answer_table.csv`](outputs/answer_table.csv).

## Repository structure

```text
zippto-night-owl/
├── data/
│   └── zippto_night_owl_v1.1.zip      # supplied source dataset
├── assets/                            # DejaVu fonts used for rupee-safe PDF output
├── dashboard/
│   └── app.py                         # Streamlit dashboard
├── outputs/
│   ├── summary.json                   # verified KPIs and experiment tests
│   ├── post_launch_dashboard.csv.gz   # cleaned dashboard-level order data
│   ├── cleaned_all_delivered_orders.csv.gz
│   ├── answer_table.csv
│   ├── data_quality_log.csv
│   ├── data_quality_detail.csv
│   ├── economics_by_hour_band.csv
│   ├── economics_by_city.csv
│   ├── economics_by_city_hour_band.csv
│   ├── city_net_gmv.csv
│   ├── city_night_margin.csv
│   ├── experiment_summary.csv
│   └── experiment_weekly.csv
├── reports/
│   ├── cfo_memo.pdf                   # one-page CFO memo
│   ├── analysis_report.pdf            # detailed report
│   └── 12_answers.md
├── sql/analysis_queries.sql           # Q1–Q12 + M2 and M4 queries
├── analyze.py                         # cleaning + metrics + experiment pipeline
├── build_database.py                  # creates local SQLite database
├── create_reports.py                  # regenerates PDF reports
├── requirements.txt
└── README.md
```

## Run locally

Use Python 3.10+.

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the full cleaning and analysis pipeline
python analyze.py

# 3. Build a local SQLite database for the SQL file
python build_database.py

# 4. Launch the dashboard
streamlit run dashboard/app.py

# 5. Rebuild the PDF reports after changing the analysis
python create_reports.py
```

On the first run, `analyze.py` extracts the supplied ZIP into `data/raw/`. The raw extracted folder and generated SQLite database are ignored by Git. The committed compressed analysis outputs let the dashboard run immediately without rerunning the full pipeline.

## Data definitions and method

- **Night:** orders placed from 00:00 through 03:59 IST.
- **Since launch:** order timestamp on or after 28 September 2026, 00:00 IST.
- **Order metrics:** cleaned, delivered, non-test orders only.
- **Timezone:** `legacy_pos` timestamps (UTC / `Z`) are converted to `Asia/Kolkata` before hour-band classification; `app` timestamps are already IST.
- **Duplicates:** retain one row per `order_id` after timestamp and city normalization.
- **City standardization:** map Bangalore/BLR to Bengaluru, Bombay to Mumbai, Gurgaon to Gurugram, and Hyd to Hyderabad; trim whitespace and standardize case.
- **Refunds:** refund rows have negative GMV and an `-R` suffix; link to the parent order, sum the refund amount, and subtract it from GMV. Refund rows are not counted as delivered orders.
- **Net revenue:** `22% × (GMV − refunds − discount) + delivery fee`.
- **Contribution margin:** net revenue minus rider cost, packaging cost, and allocated night-store cost.
- **Fixed store costs:** ₹2,300 per night-enabled store per night. There are 16 night-enabled stores and 56 nights in the post-launch observation window, so total fixed night-store cost is ₹20,60,800. Allocate each city's full store-night cost across that city's night orders; zero-order store-nights remain in the fixed-cost pool. The city allocations sum to the overall night fixed-cost pool.
- **Night repeat rate:** customers with at least two night orders divided by customers with at least one night order.
- **Experiment denominator:** all assigned customers, including users with zero night orders.

## Experiment interpretation

The free-delivery group had 0.747 night orders per assigned user versus 0.650 for control (+14.85%). The frequency difference is statistically significant (95% CI for absolute difference +0.067 to +0.126; p<0.001). Night conversion is not statistically different (21.53% vs 21.18%; p=0.377), and AOV is not different (₹475.54 vs ₹474.54; customer-cluster bootstrap 95% CI for AOV difference (see `outputs/summary.json` for exact bounds); p=0.690). Free delivery also worsens night contribution margin per assigned user by about ₹19.45 (95% CI -₹20.81 to -₹18.10; p<0.001).

The weekly frequency gap falls from +0.029 orders per assigned user in the first week to approximately zero in the final week. This is descriptive evidence of a fading novelty effect, not a standalone causal interaction test. City mix is balanced (chi-square p=0.492); signup-date standardized mean difference is 0.026.

## Dashboard features

- Filters: city, hour band, week, experiment group.
- KPIs: delivered orders, GMV, AOV, contribution margin/order, on-time %, repeat rate.
- Charts: weekly orders and margin, economics by hour band, city contribution margin.
- Drill-down: filtered order-level detail including discounts, refunds, revenue, rider/packaging/store costs, and margin.

## Publish for the challenge

1. Create a **public GitHub repository** and upload this project folder.
2. In Streamlit Community Cloud, create an app from that repository and set the main file path to `dashboard/app.py`.
3. Keep the source ZIP and compressed dashboard dataset under `data/` and `outputs/`; these are required for a reproducible public app.
4. Add the public GitHub URL and Streamlit app URL to your submission form.

The project files are prepared locally; GitHub and Streamlit publication still require signing in to those services and completing their publish steps.

## AI use and validation

See [`AI_USAGE.md`](AI_USAGE.md) for where AI assisted, how outputs were verified, and an example of an AI-generated error caught during validation.
