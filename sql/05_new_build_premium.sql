-- New-build premium, compared like for like: same district, same property type,
-- same year. A national median comparison would be biased because new builds
-- are concentrated in cheaper, growing areas.
WITH cell AS (
    SELECT
        sale_year, district, property_type,
        MEDIAN(price) FILTER (WHERE is_new_build)     AS median_new,
        MEDIAN(price) FILTER (WHERE NOT is_new_build) AS median_established,
        COUNT(*)      FILTER (WHERE is_new_build)     AS n_new,
        COUNT(*)      FILTER (WHERE NOT is_new_build) AS n_established
    FROM sales
    GROUP BY ALL
    HAVING COUNT(*) FILTER (WHERE is_new_build) >= 10
       AND COUNT(*) FILTER (WHERE NOT is_new_build) >= 10
)
SELECT
    property_type,
    COUNT(*)                                                         AS district_cells,
    SUM(n_new)                                                       AS new_build_sales,
    -- weight each district by its new-build volume
    ROUND(SUM(n_new * (median_new / median_established - 1)) / SUM(n_new) * 100, 1)
                                                                     AS like_for_like_premium_pct,
    ROUND(MEDIAN(median_new / median_established - 1) * 100, 1)      AS median_district_premium_pct
FROM cell
GROUP BY property_type
ORDER BY property_type;
