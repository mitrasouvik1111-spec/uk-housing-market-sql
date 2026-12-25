-- Flats vs houses: how has each held value? Year-on-year median change by
-- property type, London vs rest. Flats have lagged since the cladding/leasehold
-- issues and higher rates hit buy-to-let investors.
WITH t AS (
    SELECT
        CASE WHEN is_london THEN 'London' ELSE 'Rest of England & Wales' END AS market,
        CASE property_type WHEN 'D' THEN 'Detached' WHEN 'S' THEN 'Semi-detached'
                           WHEN 'T' THEN 'Terraced' ELSE 'Flat' END        AS property_type,
        sale_year,
        MEDIAN(price) AS median_price,
        COUNT(*)      AS transactions
    FROM sales
    GROUP BY ALL
)
SELECT *,
       ROUND((median_price / LAG(median_price) OVER (PARTITION BY market, property_type
                                                     ORDER BY sale_year) - 1) * 100, 1) AS yoy_pct,
       ROUND(transactions * 100.0 / SUM(transactions) OVER (PARTITION BY market, sale_year), 1)
                                                                                     AS share_of_sales_pct
FROM t
ORDER BY market, property_type, sale_year;
