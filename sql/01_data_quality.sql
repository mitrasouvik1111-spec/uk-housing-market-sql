-- How much of the raw file survives cleaning, and why rows were dropped.
SELECT
    COUNT(*)                                                        AS raw_rows,
    COUNT(*) FILTER (WHERE record_status = 'D')                     AS deleted_records,
    COUNT(*) FILTER (WHERE ppd_category = 'B')                      AS category_b_sales,
    COUNT(*) FILTER (WHERE property_type = 'O')                     AS other_property_type,
    COUNT(*) - COUNT(DISTINCT transaction_id)                       AS duplicate_ids,
    (SELECT COUNT(*) FROM sales)                                    AS clean_rows,
    ROUND((SELECT COUNT(*) FROM sales) * 100.0 / COUNT(*), 1)       AS pct_kept
FROM raw_sales;
