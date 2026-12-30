# Delivery reliability & customer experience
**Audience:** marketplace operations and customer experience leads | **Purpose:** portfolio case using historical Olist data, not an instruction to a real business.
## Decision in brief
Investigate delivery-promise reliability in high-volume or high-lateness segments before changing promises or carrier allocation. Start with Rio de Janeiro (RJ) and Bahia (BA) for elevated observed rates and São Paulo (SP) for absolute volume. Treat these as leads to validate, not evidence that geography causes delay.
## Evidence
- Of 99,441 orders, 96,470 met the delivered-with-actual-and-estimate eligibility rule; 7,826 were late (8.1%). Median purchase-to-delivery time was 10.2 days and p90 was 23.1 days among delivered orders with recorded, nonnegative durations.
- SP had 2,387 late of 40,494 eligible (5.9%). RJ had 1,664 of 12,350 (13.5%); BA had 457 of 3,256 (14.0%). Counts matter alongside rates. These are full-history aggregates, not contemporaneous benchmarks.
- Among eligible orders with a valid review, the average order-level score was 4.294 for 88,163 on-time orders versus 2.567 for 7,661 late orders: a -1.728 point descriptive difference. Missing reviews and customer selection can bias this comparison; it does not establish that late delivery caused the difference.
- In the RJ / bed_bath_table slice, 224 of 1,357 eligible orders were late (16.5%). The dashboard slice was reconciled against SQL. Categories overlap when an order contains multiple categories, so do not add their counts.
## Suggested follow-up
1. Operations: validate current timestamp quality and delivery-promise rules; separate carrier, seller, lane, season and product mix. Review the highest absolute late volumes alongside rates and exposure, with minimum sample sizes.
2. Customer experience: examine a representative sample of late-order contacts and review themes, including orders without reviews. Do not infer an individual customer's reason from a score alone.
3. Analytics: establish a recent baseline and prospectively test a bounded intervention, such as revised promise estimates or fulfillment escalation on selected lanes. Compare a suitable control and predefine guardrails. Track eligible volume, late rate, p90 duration, review coverage and score, and segment-level effects weekly. Investigate trade-offs before rollout.
## Caveats and quality
Source is the historical Olist public dataset, not current company data. Lateness uses the dataset's estimate, not a standardized SLA. Edge months may be incomplete; small segments are noisy. Review scores are averaged within order and then across rated orders; no causal adjustment is made. Quality checks found no duplicate order keys or unmatched customer/product joins, and eight delivered orders with missing actual timestamps; the latter are excluded from eligibility. See `README.md`, `model.sql` and `outputs/quality.json` for definitions and checks.
