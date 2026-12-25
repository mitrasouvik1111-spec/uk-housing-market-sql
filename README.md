# UK Housing Market Analytics in SQL

**2.3 million property sales, 7 SQL queries, one natural experiment.**
An end-to-end analysis of every residential sale in England & Wales from 2023 to 2025, using HM Land Registry's Price Paid data and DuckDB.

**[▶ Open the interactive dashboard](https://mitrasouvik1111-spec.github.io/uk-housing-market-sql/)**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![DuckDB](https://img.shields.io/badge/SQL-DuckDB-FFF000?logo=duckdb&logoColor=black)
![Plotly](https://img.shields.io/badge/Dashboard-Plotly-3F4F75?logo=plotly&logoColor=white)
![Data](https://img.shields.io/badge/Data-HM%20Land%20Registry-0b0c0c)

---

## Key findings

| # | Question | Answer |
|---|----------|--------|
| 1 | Did the April 2025 stamp duty rise change behaviour? | **Yes, dramatically.** Completions in March 2025 were **+112%** on March 2024, then **−35%** in April. |
| 2 | Was the rush driven by the tax? | The bigger the tax increase, the bigger the rush: **+170%** for £425k+ homes, **+136%** for £250k–£425k, **+71%** for £125k–£250k, but only **+9%** under £125k, where the tax didn't change. |
| 3 | Did prices jump in March 2025? | No. Outside London the median rose from £280k to £302.5k and then fell to £240k in April, but that was **a change in the mix of homes sold, not in prices.** Expensive homes completed early, cheaper ones were left for April. |
| 4 | Do prices cluster? | **Two thirds** of sales between £150k and £600k are at an exact multiple of £5,000. The £5k bucket ending at £500,000 has **3.4×** the sales of the bucket just above it. |
| 5 | How much more do new builds cost, like for like? | Compared within the same district, year and property type: **flats +48%, terraced +31%, semi-detached +15%, detached +4%**. |
| 6 | Where are prices rising? | The North West and Wales lead 2025: Blaenau Gwent **+10.7%**, Salford **+10.3%**, Liverpool **+8.5%**. Central London lags: Hammersmith & Fulham **−6.7%**, Islington **−4.8%**, Westminster **−4.1%**. |

---

## 1. The stamp duty deadline, a natural experiment

On 1 April 2025 the stamp duty nil-rate band fell from £250k to £125k, and first-time buyer relief fell from £425k to £300k. The tax increase grew with price, and homes under £125k were unaffected, so they work as a **control group**.

![Stamp duty rush](reports/figures/stamp_duty_rush.png)

The rush rises with the size of the tax change, which is what a genuine tax effect looks like. The April slump mirrors it, because many buyers who would have completed in April–May brought their sale forward.

![Monthly trend](reports/figures/monthly_trend.png)

> **Analyst's lesson:** read the bottom panel carefully. The median price spikes in March and dips in April and May. A naive reading is "prices jumped then crashed"; the real reason is that the mix of homes sold changed. That's why the district league table below uses **mix-adjusted** price changes.

## 2. Round-number pricing

![Price heaping](reports/figures/price_heaping.png)

Sales pile up at £5k marks and even more at £50k marks (orange). The bucket ending at £425k (the old first-time buyer limit) has only **1.4×** the sales of the bucket above it, while round £400k has **2.2×** and £500k has **3.4×**. Under the "slice" stamp duty system, crossing a threshold only taxes the amount above it, so **psychology, not tax, drives most of the clustering.**

## 3. New-build premium, compared fairly

![New build premium](reports/figures/new_build_premium.png)

New builds are concentrated in cheaper growth areas, so a national median comparison understates the premium. The query compares new and established homes **within the same district, year and property type**, with at least 10 sales of each, and weights each district by its new-build volume. The data has no floor area, so part of the premium reflects size and specification, not just "newness".

## 4. District league table (mix-adjusted)

![District league](reports/figures/district_league.png)

Each district's change is the average of its property-type price changes, weighted by its own sales mix. That way a district doesn't look "up" just because it sold more detached houses this year. The table covers 316 districts with at least 300 sales. In 2025 the median London borough rose **+0.6%**, against **+1.9%** elsewhere. Flats were the weakest property type: **−1.1%** in London and **−0.3%** elsewhere, while terraced houses outside London rose **+3.5%**.

---

## How it works

```
sql/
├── 00_load.sql               # typed load of raw CSVs → raw_sales; clean, deduplicated → sales
├── 01_data_quality.sql       # row counts and exclusion reasons
├── 02_monthly_trend.sql      # monthly volume & median; 3-month rolling window
├── 03_stamp_duty_deadline.sql# YoY change by price band via a self-join on month − 1 year
├── 04_price_heaping.sql      # £5k bucket distribution and round-price share
├── 05_new_build_premium.sql  # within-district medians, weighted aggregation
├── 06_district_league.sql    # mix-adjusted YoY change, RANK() window
└── 07_flats_lease.sql        # property type trends with LAG() and share-of-total windows
run_analysis.py               # downloads data, runs SQL, writes CSVs, charts and dashboard
reports/                      # query outputs (CSV), summary.json, figures/
docs/index.html               # interactive Plotly dashboard (GitHub Pages)
```

**SQL techniques used:** CTEs, window functions (`ROW_NUMBER`, `RANK`, `LAG`, rolling `MEDIAN ... ROWS BETWEEN`), filtered aggregates (`COUNT(*) FILTER (WHERE ...)`), self-joins on date offsets, `GROUP BY ALL`, regex extraction and conditional bucketing.

### Data cleaning

| Step | Rows |
|------|-----:|
| Raw records, 2023–2025 | 2,799,344 |
| − Category B (repossessions, buy-to-let company sales, non-market transfers) | 494,413 |
| − "Other" property type (commercial, land, garages) | 159,687 |
| − prices outside £10k–£20m, duplicates, deleted records | small |
| **Clean residential market sales** | **2,304,835 (82.3%)** |

Some sales fall into more than one excluded group, so the exclusion rows add up to more than the gap between the raw and clean totals.

### Run it yourself

```bash
pip install -r requirements.txt
python run_analysis.py                     # downloads ~490 MB of CSVs to data/, ~1 minute to run
python run_analysis.py --years 2024 2025   # any years from 1995 onwards
```

### Caveats

- Land Registry dates are **completion** dates, and the most recent months fill in as late registrations arrive.
- There is no floor area or bedroom count, so premiums and price levels are not adjusted for size.
- Medians, not hedonic indices: these are descriptive statistics, not an official house price index.

---

**Data:** Contains HM Land Registry data © Crown copyright and database right 2026. This data is licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
**Author:** [Souvik Mitra](https://www.linkedin.com/in/mitrasouvik1111): MSc Financial Data Science, University of Surrey.
