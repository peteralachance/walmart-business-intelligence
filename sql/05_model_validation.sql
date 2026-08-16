/*
===============================================================================
Walmart Business Intelligence
Silver and Gold Model Validation

Author:
    Peter Lachance

Purpose:
    Validate the dbt-generated Silver and Gold analytical models after
    successful dbt execution.

Validation areas:
    - Staging and intermediate model availability
    - Required analytical fields
    - Dimension-key uniqueness
    - Current SCD2 fact population
    - Historical-version structure
    - Silver-to-Gold sales reconciliation
    - Current-version field consistency

Recommended execution order:
    1. Run sql/01_environment_setup.sql
    2. Run sql/02_storage_integration_and_stage.sql
    3. Run sql/03_bronze_tables_and_load.sql
    4. Run sql/04_source_validation.sql
    5. Run dbt models and tests
    6. Run this validation script
===============================================================================
*/


-- =============================================================================
-- 1. Session context
-- =============================================================================

USE ROLE ACCOUNTADMIN;
USE WAREHOUSE WALMART_BI_WH;
USE DATABASE WALMART_BI_DB;


-- =============================================================================
-- 2. Silver staging model row counts
-- =============================================================================

SELECT
    'STG_DEPARTMENT' AS MODEL_NAME,
    COUNT(*) AS ROW_COUNT
FROM SILVER.STG_DEPARTMENT

UNION ALL

SELECT
    'STG_STORE',
    COUNT(*)
FROM SILVER.STG_STORE

UNION ALL

SELECT
    'STG_FACT',
    COUNT(*)
FROM SILVER.STG_FACT;


/*
Expected source-aligned counts:

    STG_DEPARTMENT = 421570
    STG_STORE      = 45
    STG_FACT       = 8190
*/


-- =============================================================================
-- 3. Silver intermediate model row counts
-- =============================================================================

SELECT
    'INT_STORE_DIMENSION' AS MODEL_NAME,
    COUNT(*) AS ROW_COUNT
FROM SILVER.INT_STORE_DIMENSION

UNION ALL

SELECT
    'INT_DATE_DIMENSION',
    COUNT(*)
FROM SILVER.INT_DATE_DIMENSION

UNION ALL

SELECT
    'INT_SALES_FACT',
    COUNT(*)
FROM SILVER.INT_SALES_FACT;


/*
These counts document the transformed analytical grain produced by dbt.
*/


-- =============================================================================
-- 4. Silver analytical-field validation
-- =============================================================================

SELECT
    'INT_STORE_DIMENSION_REQUIRED_FIELDS' AS VALIDATION,
    CASE
        WHEN COUNT_IF(STORE_TYPE IS NULL) = 0
         AND COUNT_IF(STORE_SIZE IS NULL) = 0
        THEN 'PASS'
        ELSE 'FAIL'
    END AS STATUS,
    COUNT_IF(STORE_TYPE IS NULL) AS NULL_STORE_TYPE,
    COUNT_IF(STORE_SIZE IS NULL) AS NULL_STORE_SIZE
FROM SILVER.INT_STORE_DIMENSION;


SELECT
    'INT_SALES_FACT_ANALYTICAL_FIELDS' AS VALIDATION,
    CASE
        WHEN COUNT_IF(TEMPERATURE IS NULL) = 0
         AND COUNT_IF(FUEL_PRICE IS NULL) = 0
         AND COUNT_IF(CPI IS NULL) = 0
         AND COUNT_IF(UNEMPLOYMENT IS NULL) = 0
        THEN 'PASS'
        ELSE 'REVIEW'
    END AS STATUS,
    COUNT_IF(TEMPERATURE IS NULL) AS NULL_TEMPERATURE,
    COUNT_IF(FUEL_PRICE IS NULL) AS NULL_FUEL_PRICE,
    COUNT_IF(CPI IS NULL) AS NULL_CPI,
    COUNT_IF(UNEMPLOYMENT IS NULL) AS NULL_UNEMPLOYMENT
FROM SILVER.INT_SALES_FACT;


/*
"REVIEW" rather than automatic failure is used for analytical fields because
source-level missingness should be evaluated according to the transformation
logic and documented data behavior rather than assumed to be invalid.
*/


-- =============================================================================
-- 5. Gold dimension row counts
-- =============================================================================

SELECT
    'DIM_DATE' AS TABLE_NAME,
    COUNT(*) AS ROW_COUNT
FROM GOLD.DIM_DATE

UNION ALL

SELECT
    'DIM_STORE',
    COUNT(*)
FROM GOLD.DIM_STORE;


-- =============================================================================
-- 6. Gold dimension-key uniqueness
-- =============================================================================

SELECT
    'DIM_DATE_DATE_ID_UNIQUENESS' AS VALIDATION,
    CASE
        WHEN COUNT(*) = COUNT(DISTINCT DATE_ID)
        THEN 'PASS'
        ELSE 'FAIL'
    END AS STATUS,
    COUNT(*) AS ROW_COUNT,
    COUNT(DISTINCT DATE_ID) AS UNIQUE_DATE_IDS
FROM GOLD.DIM_DATE;


SELECT
    'DIM_STORE_BUSINESS_KEY_UNIQUENESS' AS VALIDATION,
    CASE
        WHEN COUNT(*) = COUNT(DISTINCT STORE_DEPT_KEY)
        THEN 'PASS'
        ELSE 'FAIL'
    END AS STATUS,
    COUNT(*) AS ROW_COUNT,
    COUNT(DISTINCT STORE_DEPT_KEY) AS UNIQUE_STORE_DEPT_KEYS
FROM GOLD.DIM_STORE;


-- =============================================================================
-- 7. Gold SCD2 fact inventory
-- =============================================================================

SELECT
    COUNT(*) AS TOTAL_VERSIONS,
    COUNT(DISTINCT FACT_KEY) AS BUSINESS_RECORDS,
    COUNT_IF(VRSN_END_DATE IS NULL) AS CURRENT_VERSIONS,
    COUNT_IF(VRSN_END_DATE IS NOT NULL) AS HISTORICAL_VERSIONS
FROM GOLD.FACT_SALES;


/*
A newly built model may contain no historical versions until a tracked
business record changes in a subsequent run.

Once changes occur, prior versions should remain in FACT_SALES with a
populated VRSN_END_DATE while one current version remains active.
*/


-- =============================================================================
-- 8. One-current-version-per-business-record validation
-- =============================================================================

SELECT
    'FACT_SALES_CURRENT_VERSION_INTEGRITY' AS VALIDATION,
    CASE
        WHEN COUNT_IF(CURRENT_VERSION_COUNT <> 1) = 0
        THEN 'PASS'
        ELSE 'FAIL'
    END AS STATUS,
    COUNT(*) AS BUSINESS_RECORDS,
    COUNT_IF(CURRENT_VERSION_COUNT <> 1) AS INVALID_BUSINESS_RECORDS
FROM (
    SELECT
        FACT_KEY,
        COUNT_IF(VRSN_END_DATE IS NULL) AS CURRENT_VERSION_COUNT
    FROM GOLD.FACT_SALES
    GROUP BY FACT_KEY
);


/*
Every FACT_KEY should have exactly one current version.
*/


-- =============================================================================
-- 9. Historical SCD2 version review
-- =============================================================================

SELECT
    FACT_KEY,
    COUNT(*) AS VERSION_COUNT,
    MIN(VRSN_START_DATE) AS FIRST_VERSION_START,
    MAX(VRSN_START_DATE) AS MOST_RECENT_VERSION_START
FROM GOLD.FACT_SALES
GROUP BY FACT_KEY
HAVING COUNT(*) > 1
ORDER BY VERSION_COUNT DESC, FACT_KEY
LIMIT 20;


/*
If historical changes have been introduced and processed, this query provides
examples of business records with multiple retained versions.

No rows on an initial clean build are not automatically a failure.
*/


-- =============================================================================
-- 10. Silver-to-Gold current sales reconciliation
-- =============================================================================

WITH reconciliation AS (

    SELECT
        'SILVER' AS LAYER,
        COUNT(*) AS ROW_COUNT,
        SUM(WEEKLY_SALES) AS TOTAL_WEEKLY_SALES
    FROM SILVER.INT_SALES_FACT

    UNION ALL

    SELECT
        'GOLD_CURRENT',
        COUNT(*) AS ROW_COUNT,
        SUM(STORE_WEEKLY_SALES) AS TOTAL_WEEKLY_SALES
    FROM GOLD.FACT_SALES
    WHERE VRSN_END_DATE IS NULL
)

SELECT *
FROM reconciliation;


/*
The current Gold fact population should reconcile to the Silver analytical
fact at the current business-record grain.
*/


-- =============================================================================
-- 11. Explicit Silver-to-Gold reconciliation status
-- =============================================================================

WITH silver_totals AS (
    SELECT
        COUNT(*) AS ROW_COUNT,
        SUM(WEEKLY_SALES) AS TOTAL_WEEKLY_SALES
    FROM SILVER.INT_SALES_FACT
),

gold_totals AS (
    SELECT
        COUNT(*) AS ROW_COUNT,
        SUM(STORE_WEEKLY_SALES) AS TOTAL_WEEKLY_SALES
    FROM GOLD.FACT_SALES
    WHERE VRSN_END_DATE IS NULL
)

SELECT
    'SILVER_TO_GOLD_RECONCILIATION' AS VALIDATION,

    CASE
        WHEN s.ROW_COUNT = g.ROW_COUNT
         AND ROUND(s.TOTAL_WEEKLY_SALES, 2)
             = ROUND(g.TOTAL_WEEKLY_SALES, 2)
        THEN 'PASS'
        ELSE 'FAIL'
    END AS STATUS,

    s.ROW_COUNT AS SILVER_ROWS,
    g.ROW_COUNT AS GOLD_CURRENT_ROWS,

    s.TOTAL_WEEKLY_SALES AS SILVER_TOTAL_WEEKLY_SALES,
    g.TOTAL_WEEKLY_SALES AS GOLD_TOTAL_WEEKLY_SALES

FROM silver_totals s
CROSS JOIN gold_totals g;


-- =============================================================================
-- 12. Current-version field consistency
-- =============================================================================

WITH mismatch_check AS (

    SELECT
        COUNT(*) AS MISMATCHED_RECORDS

    FROM SILVER.INT_SALES_FACT s

    JOIN GOLD.FACT_SALES g
        ON s.FACT_KEY = g.FACT_KEY
       AND g.VRSN_END_DATE IS NULL

    WHERE
           s.WEEKLY_SALES != g.STORE_WEEKLY_SALES
        OR s.FUEL_PRICE != g.FUEL_PRICE
        OR s.TEMPERATURE != g.STORE_TEMPERATURE
        OR s.UNEMPLOYMENT != g.UNEMPLOYMENT
        OR s.CPI != g.CPI
)

SELECT
    'CURRENT_FACT_FIELD_CONSISTENCY' AS VALIDATION,

    CASE
        WHEN MISMATCHED_RECORDS = 0
        THEN 'PASS'
        ELSE 'FAIL'
    END AS STATUS,

    MISMATCHED_RECORDS

FROM mismatch_check;


/*
Expected:
    MISMATCHED_RECORDS = 0
*/


-- =============================================================================
-- 13. Optional Gold model preview
-- =============================================================================

SELECT *
FROM GOLD.DIM_STORE
ORDER BY STORE_ID
LIMIT 20;


/*
Validation complete.

The Snowflake validation queries in this script complement dbt's automated
test suite. dbt validates modeled constraints and relationships, while this
script provides additional reconciliation, historical-behavior, and
analytical-grain verification.
*/