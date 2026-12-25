-- District league table: median price and annual change, using a mix-adjusted
-- change (average of property-type medians weighted by the district's own mix)
-- so a district doesn't look "up" just because it sold more detached houses.
WITH by_type AS (
    SELECT district, county, property_type, sale_year,
           MEDIAN(price) AS med, COUNT(*) AS n
    FROM sales
    GROUP BY ALL
),
paired AS (
    SELECT a.district, a.county, a.property_type,
           a.sale_year            AS year_to,
           a.med / b.med - 1      AS type_change,
           a.n + b.n              AS weight
    FROM by_type a
    JOIN by_type b
      ON b.district = a.district AND b.property_type = a.property_type
     AND b.sale_year = a.sale_year - 1
    WHERE a.n >= 20 AND b.n >= 20
),
change AS (
    SELECT district, county, year_to,
           SUM(type_change * weight) / SUM(weight) AS mix_adj_change
    FROM paired
    GROUP BY ALL
),
level AS (
    SELECT district, sale_year, MEDIAN(price) AS median_price, COUNT(*) AS transactions
    FROM sales GROUP BY ALL
)
SELECT
    c.district, c.county, c.year_to,
    l.median_price, l.transactions,
    ROUND(c.mix_adj_change * 100, 1) AS mix_adjusted_change_pct,
    RANK() OVER (PARTITION BY c.year_to ORDER BY c.mix_adj_change DESC) AS growth_rank
FROM change c
JOIN level l ON l.district = c.district AND l.sale_year = c.year_to
WHERE l.transactions >= 300
ORDER BY c.year_to, growth_rank;
