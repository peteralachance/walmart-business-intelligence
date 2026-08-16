/*
===============================================================================
Walmart Business Intelligence
Bronze Source Validation

Author:
    Peter Lachance

Purpose:
    Validate the Bronze-layer source tables after ingestion and before
    downstream dbt transformations are executed.

Validation areas:
    - Expected row counts
    - Store coverage
    - Date ranges
    - Required key fields
    - Critical analytical fields
===============================================================================
*/


-- =============================================================================
-- 1. Session context
-- =============================================================================

USE ROLE ACCOUNTADMIN;
USE WAREHOUSE WALMART_BI_WH;
USE DATABASE WALMART_BI_DB;
USE SCHEMA BRONZE;


-- =============================================================================
-- 2. Source row counts
-- =============================================================================

SELECT 'DEPARTMENT_RAW' AS TABLE_NAME, COUNT(*) AS ROW_COUNT
FROM DEPARTMENT_RAW

UNION ALL

SELECT 'STORES_RAW', COUNT(*)
FROM STORES_RAW

UNION ALL

SELECT 'FACT_RAW', COUNT(*)
FROM FACT_RAW;

/*
Expected:
    DEPARTMENT_RAW = 421570
    STORES_RAW     = 45
    FACT_RAW       = 8190
*/


-- =============================================================================
-- 3. Store coverage
-- =============================================================================

SELECT
    'DEPARTMENT_RAW' AS TABLE_NAME,
    COUNT(DISTINCT STORE) AS DISTINCT_STORES
FROM DEPARTMENT_RAW

UNION ALL

SELECT
    'STORES_RAW',
    COUNT(DISTINCT STORE)
FROM STORES_RAW

UNION ALL

SELECT
    'FACT_RAW',
    COUNT(DISTINCT STORE)
FROM FACT_RAW;

/*
Expected:
    All three source tables should represent 45 stores.
*/


-- =============================================================================
-- 4. Source date ranges
-- =============================================================================

SELECT
    'DEPARTMENT_RAW' AS TABLE_NAME,
    MIN(DATE) AS MIN_DATE,
    MAX(DATE) AS MAX_DATE
FROM DEPARTMENT_RAW

UNION ALL

SELECT
    'FACT_RAW',
    MIN(DATE),
    MAX(DATE)
FROM FACT_RAW;


/*
The department and fact datasets should cover compatible reporting periods.
*/


-- =============================================================================
-- 5. Required-key null checks
-- =============================================================================

SELECT
    COUNT_IF(STORE IS NULL) AS NULL_STORE,
    COUNT_IF(DEPT IS NULL) AS NULL_DEPT,
    COUNT_IF(DATE IS NULL) AS NULL_DATE,
    COUNT_IF(WEEKLY_SALES IS NULL) AS NULL_WEEKLY_SALES,
    COUNT_IF(ISHOLIDAY IS NULL) AS NULL_ISHOLIDAY
FROM DEPARTMENT_RAW;


SELECT
    COUNT_IF(STORE IS NULL) AS NULL_STORE,
    COUNT_IF(TYPE IS NULL) AS NULL_TYPE,
    COUNT_IF(SIZE IS NULL) AS NULL_SIZE
FROM STORES_RAW;


SELECT
    COUNT_IF(STORE IS NULL) AS NULL_STORE,
    COUNT_IF(DATE IS NULL) AS NULL_DATE,
    COUNT_IF(ISHOLIDAY IS NULL) AS NULL_ISHOLIDAY
FROM FACT_RAW;


/*
Required key and classification fields should contain no unexpected NULLs.
*/


-- =============================================================================
-- 6. FACT_RAW analytical-field null profile
-- =============================================================================

SELECT
    COUNT(*) AS TOTAL_ROWS,
    COUNT_IF(TEMPERATURE IS NULL) AS NULL_TEMPERATURE,
    COUNT_IF(FUEL_PRICE IS NULL) AS NULL_FUEL_PRICE,
    COUNT_IF(CPI IS NULL) AS NULL_CPI,
    COUNT_IF(UNEMPLOYMENT IS NULL) AS NULL_UNEMPLOYMENT,
    COUNT_IF(MARKDOWN1 IS NULL) AS NULL_MARKDOWN1,
    COUNT_IF(MARKDOWN2 IS NULL) AS NULL_MARKDOWN2,
    COUNT_IF(MARKDOWN3 IS NULL) AS NULL_MARKDOWN3,
    COUNT_IF(MARKDOWN4 IS NULL) AS NULL_MARKDOWN4,
    COUNT_IF(MARKDOWN5 IS NULL) AS NULL_MARKDOWN5
FROM FACT_RAW;


/*
NULL markdown values are expected in the source data and were loaded from
blank, NULL, or NA source values according to CSV_FORMAT.

The null profile is documented here rather than treated automatically as a
data-quality failure.
*/


-- =============================================================================
-- 7. Basic source-domain validation
-- =============================================================================

SELECT
    TYPE,
    COUNT(*) AS STORE_COUNT
FROM STORES_RAW
GROUP BY TYPE
ORDER BY TYPE;


SELECT
    ISHOLIDAY,
    COUNT(*) AS ROW_COUNT
FROM DEPARTMENT_RAW
GROUP BY ISHOLIDAY
ORDER BY ISHOLIDAY;


SELECT
    ISHOLIDAY,
    COUNT(*) AS ROW_COUNT
FROM FACT_RAW
GROUP BY ISHOLIDAY
ORDER BY ISHOLIDAY;


/*
Next step:
    Run the dbt transformation project to create the Silver and Gold models.

After dbt completes successfully:
    Run sql/05_model_validation.sql
*/