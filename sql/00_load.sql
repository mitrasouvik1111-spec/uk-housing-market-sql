-- Load HM Land Registry Price Paid files (no header row) into one typed table.
-- {files} is replaced by the Python runner with the list of CSV paths.
CREATE OR REPLACE TABLE raw_sales AS
SELECT *
FROM read_csv(
    {files},
    header = false,
    columns = {
        'transaction_id': 'VARCHAR',
        'price':          'BIGINT',
        'transfer_date':  'TIMESTAMP',
        'postcode':       'VARCHAR',
        'property_type':  'VARCHAR',   -- D detached, S semi, T terraced, F flat, O other
        'old_new':        'VARCHAR',   -- Y new build, N established
        'duration':       'VARCHAR',   -- F freehold, L leasehold
        'paon':           'VARCHAR',
        'saon':           'VARCHAR',
        'street':         'VARCHAR',
        'locality':       'VARCHAR',
        'town':           'VARCHAR',
        'district':       'VARCHAR',
        'county':         'VARCHAR',
        'ppd_category':   'VARCHAR',   -- A standard sale, B repossession / buy-to-let / non-private
        'record_status':  'VARCHAR'    -- A added, C changed, D deleted
    }
);

-- Clean analysis table: standard residential sales only, deletions removed,
-- one row per transaction (latest record wins when a sale was amended).
CREATE OR REPLACE TABLE sales AS
WITH ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY transaction_id
                              ORDER BY CASE record_status WHEN 'C' THEN 0 ELSE 1 END) AS rn
    FROM raw_sales
    WHERE record_status <> 'D'
)
SELECT
    transaction_id,
    price,
    CAST(transfer_date AS DATE)                    AS sale_date,
    DATE_TRUNC('month', transfer_date)::DATE       AS sale_month,
    YEAR(transfer_date)                            AS sale_year,
    postcode,
    REGEXP_EXTRACT(postcode, '^([A-Z]{1,2})', 1)   AS postcode_area,
    property_type,
    old_new = 'Y'                                  AS is_new_build,
    duration,
    district,
    county,
    county = 'GREATER LONDON'                      AS is_london
FROM ranked
WHERE rn = 1
  AND ppd_category = 'A'
  AND property_type IN ('D', 'S', 'T', 'F')
  AND price BETWEEN 10000 AND 20000000;
