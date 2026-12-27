# AI usage and judgment (M7)

## Where AI helped

AI assistance was used to scaffold:
- the Python data-cleaning pipeline and reusable transformations;
- SQL for the 12 business questions and the city/hour-band economics breakdown;
- experiment analysis structure, confidence-interval reporting, and weekly novelty review;
- Streamlit dashboard layout and interactive filter/drill-down implementation;
- report and CFO memo drafting.

## How outputs were checked

The final outputs were validated against the source data and cost sheet:
1. Reconciled 340,249 raw rows to 336,547 unique `order_id` values after removing 3,702 duplicate rows.
2. Confirmed 102,224 `legacy_pos` rows are timestamped in UTC and converted them to IST before classifying the 00:00–04:00 window.
3. Reconciled 917 raw test flags to 900 unique test rows remaining after deduplication.
4. Verified refund transactions are negative-GMV rows linked through the `-R` suffix and are excluded from delivered-order counts.
5. Recomputed the night fixed-cost pool: 16 enabled stores × 56 nights × ₹2,300 = ₹20,60,800.
6. Executed the SQL queries against the generated SQLite database and checked the outputs against the Python summary.
7. Recomputed customer-level experiment outcomes with zero-order assigned users included in the denominator; used customer-cluster bootstrap for AOV uncertainty.

## One place AI was wrong

An early AI-generated draft reported a night repeat rate of 39.27%. That was incorrect because it did not apply the exact denominator in the problem statement. The required denominator is customers with at least one night order since launch. Recounting night orders per distinct customer gives 8,968 night customers, of whom 7,687 placed at least two night orders: **85.72%**. The final number is computed from customer-level counts in the analysis pipeline.

## Human review still required

The cost allocation follows the supplied cost sheet and stated instruction to include store-nights with no orders. The recommendation would change if Zippto can close stores, flex staffing, or otherwise avoid some fixed night-store cost. The novelty readout is descriptive; a longer experiment or pre-registered time-interaction analysis would be needed before claiming a persistent long-term causal effect.
