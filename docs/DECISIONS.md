# Technical & Analytical Decisions Log (DECISIONS.md)

### Measured Data Quality Audit (Stage 1 & 2 Execution)
- **Total Raw Records Processed:** 158,946 rows (January 1, 2020 – October 31, 2025).
- **Final Validated Market-Days:** 105,295 market-days.
- **Rejection Breakdown:**
  - `bad_price_unit`: 633 rows (units not in accepted `rs/quintal`).
  - `bad_price`: 315 rows (zero price or above ₹100,000/qtl threshold).
  - `bad_range`: 315 rows (inverted price boundaries where min > max or modal out of range).
  - `bad_arrival_unit`: 472 rows (unrecognized arrival units such as baskets/crates).
  - `bad_date`: 158 rows (unparseable date strings).
  - `ok` rows accepted: 157,053 rows across Onion (52,322), Potato (52,455), and Tomato (52,276).

---

### Decision 1: Aggregation of Varieties to One Market-Day Price
- **Problem:** A single APMC mandi frequently reports multiple varieties for the same staple commodity on the same date (e.g., "Red", "Local", "Hybrid").
- **Evidence:** Naively treating varieties as separate observations skews market-level pricing or overweights mandis with finer variety breakdowns.
- **Options:** (1) Take a simple unweighted arithmetic mean across varieties; (2) Filter for only the primary variety; (3) Compute an arrivals-weighted mean across varieties.
- **Choice:** **Option 3 (Arrivals-weighted mean).** When daily arrival tonnage is reported per variety, modal prices are weighted by volume ($P_{market} = \frac{\sum P_{modal} \times A}{\sum A}$). If arrival quantities are missing/zero, it falls back cleanly to the arithmetic mean across varieties for that market-day.

---

### Decision 2: Daily National Benchmark Metric (Median vs. Mean)
- **Problem:** How to summarize daily market prices across diverse mandis into a robust national benchmark price.
- **Evidence:** Wholesale prices exhibit heavy-tailed distributions and recording fat-finger errors (e.g., miskeyed decimal places, single distress sales). Arithmetic averages are sensitive to extreme values.
- **Options:** (1) Arithmetic Mean; (2) Volume-weighted average price across all markets; (3) Median of market-day prices.
- **Choice:** **Option 3 (Median).** The median represents the price paid by the typical mandi while providing mathematical immunity against extreme single-market outliers or data entry typos.

---

### Decision 3: Suspect Outlier Rule (Relative to Same-Day Cross-Market Median)
- **Problem:** Data entry errors exist in mandi reports (e.g., Rs 150/quintal entered as Rs 15,000/quintal or Rs 15/quintal), but agricultural commodities genuinely experience massive national price spikes during crunches.
- **Evidence:** Fixed global thresholds fail because Rs 6,000/quintal is absurd for potatoes during harvest season, but completely normal during severe off-season shortages.
- **Options:** (1) Static min/max filters; (2) Time-series deviation (z-score against rolling history); (3) Cross-sectional ratio against the same day's cross-market median.
- **Choice:** **Option 3.** A market-day price is flagged as suspect only if its ratio to the *same day's median across reporting markets* is $< 0.25$ or $> 4.0$, provided at least `MIN_MARKETS` (5) reported that day. Genuine macro price surges lift all markets simultaneously and remain unflagged; localized fat-finger errors stick out sharply and are filtered out.

---

### Decision 4: Exclusion of Low-Coverage Days (`MIN_MARKETS < 5`)
- **Problem:** On regional holidays, weekends, or system outages, only 1 or 2 isolated mandis may submit reports, producing spurious swings in trend analysis.
- **Evidence:** Days with 1 or 2 reporting mandis show erratic day-to-day volatility unrepresentative of the broader wholesale market.
- **Options:** (1) Interpolate or forward-fill missing days; (2) Include all days regardless of market count; (3) Flag low-coverage days (`low_coverage = n_markets < 5`) and exclude them from benchmark trends.
- **Choice:** **Option 3.** Benchmark trends and rolling windows filter `WHERE NOT low_coverage`, preventing thin reporting days from distorting weekly moving averages and year-over-year figures.

---

### Decision 5: Streaming Chunk Size (`CHUNK_ROWS = 500_000`)
- **Problem:** Selecting a chunk size for `pd.read_csv(..., chunksize=...)` that balances memory safety on a multi-GB CSV against Python/Pandas per-chunk loop overhead.
- **Evidence:** A 500k-row chunk occupies ~100–250 MB in RAM (well below laptop memory limits), whereas 50k rows incurs 10x more Python groupby/concat overhead and 5M rows risks memory pressure during string/datetime parsing.
- **Choice:** **500,000 rows per chunk**, verified for exact mathematical equivalence against one-shot processing via `test_chunked_equals_one_shot`.

---

### Decision 6: Buy-Timing Backtest Behavior (`mandi/backtest.py`)
- **Finding 1 (34–37 Ties of 68 Months):** In 34/68 months (Onion), 35/68 (Potato), and 37/68 (Tomato), `saving_pct == 0.0` because Day 1's price was already at or below the trailing 364-day median, so both baseline and rule bought on Day 1.
- **Finding 2 (-119.58% Worst Onion Month in Oct 2023):** On `2023-10-01`, Onion opened at `2,010.83` Rs/qtl (above its trailing median). The rule waited for a dip, got caught by the mid-month supply shock (`ONION_SPIKE_1` starting Oct 15), and was forced by month-end fallback to buy on `2023-10-31` at `4,415.36` Rs/qtl — illustrating why price-only rules fail during supply crunches without arrival-shock overrides.


