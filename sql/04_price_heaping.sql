-- Do sale prices bunch at round numbers and just under tax thresholds?
-- £5k buckets labelled by their upper bound, so a sale at exactly £250,000 sits in
-- the "up to £250k" bucket (the last price before the next stamp duty slice).
-- round_share = fraction of sales in the bucket priced at an exact multiple of £5,000.
SELECT
    sale_year,
    CAST(CEIL(price / 5000.0) * 5000 AS BIGINT)        AS bucket_end,
    COUNT(*)                                           AS transactions,
    ROUND(AVG(CASE WHEN price % 5000 = 0 THEN 1 ELSE 0 END), 3) AS round_share
FROM sales
WHERE price > 150000 AND price <= 600000
GROUP BY ALL
ORDER BY sale_year, bucket_end;
