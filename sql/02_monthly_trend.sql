-- Monthly transactions and median price, London vs rest of England & Wales,
-- with a 3-month rolling median to smooth noise.
WITH monthly AS (
    SELECT
        sale_month,
        CASE WHEN is_london THEN 'London' ELSE 'Rest of England & Wales' END AS market,
        COUNT(*)                     AS transactions,
        MEDIAN(price)                AS median_price
    FROM sales
    GROUP BY ALL
)
SELECT
    *,
    MEDIAN(median_price) OVER (PARTITION BY market ORDER BY sale_month
                               ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS median_price_3m
FROM monthly
ORDER BY market, sale_month;
