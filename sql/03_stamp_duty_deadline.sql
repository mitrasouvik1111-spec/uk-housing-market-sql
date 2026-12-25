-- The 1 April 2025 stamp duty change: the nil-rate band fell from £250k to £125k
-- and first-time buyer relief from £425k to £300k. Did buyers rush to complete
-- before the deadline? Compare each month's volume with the same month in the
-- previous year, split by price band (bands that gained the most tax should rush hardest).
WITH banded AS (
    SELECT
        sale_month,
        CASE
            WHEN price <  125000 THEN '1. under £125k'
            WHEN price <  250000 THEN '2. £125k-£250k'
            WHEN price <  425000 THEN '3. £250k-£425k'
            ELSE                      '4. £425k+'
        END AS price_band
    FROM sales
),
counts AS (
    SELECT sale_month, price_band, COUNT(*) AS transactions
    FROM banded
    GROUP BY ALL
)
SELECT
    c.sale_month,
    c.price_band,
    c.transactions,
    p.transactions                                                    AS transactions_prev_year,
    ROUND((c.transactions - p.transactions) * 100.0 / p.transactions, 1) AS yoy_change_pct
FROM counts c
LEFT JOIN counts p
       ON p.price_band = c.price_band
      AND p.sale_month = c.sale_month - INTERVAL 1 YEAR
ORDER BY c.price_band, c.sale_month;
