/*
===============================================================================
Walmart Business Intelligence
Bronze Tables and Source Data Load

Author:
    Peter Lachance

Purpose:
    Create the Bronze-layer raw tables and load the Walmart source CSV files
    from the configured Amazon S3 external stage.

Source files:
    department.csv
    stores.csv
    fact.csv

Design principles:
    - Preserve source structure in raw tables.
    - Reload deterministically without duplicate records.
    - Abort on load errors rather than silently skipping invalid rows.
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
-- 2. Bronze raw tables
-- =============================================================================

CREATE TABLE IF NOT EXISTS DEPARTMENT_RAW (
    STORE          INTEGER,
    DEPT           INTEGER,
    DATE           DATE,
    WEEKLY_SALES   NUMBER(14,2),
    ISHOLIDAY      BOOLEAN
)
COMMENT = 'Raw department-level weekly sales source data';


CREATE TABLE IF NOT EXISTS STORES_RAW (
    STORE          INTEGER,
    TYPE           VARCHAR(1),
    SIZE           INTEGER
)
COMMENT = 'Raw store attribute source data';


CREATE TABLE IF NOT EXISTS FACT_RAW (
    STORE          INTEGER,
    DATE           DATE,
    TEMPERATURE    NUMBER(10,4),
    FUEL_PRICE     NUMBER(10,4),
    MARKDOWN1      NUMBER(14,4),
    MARKDOWN2      NUMBER(14,4),
    MARKDOWN3      NUMBER(14,4),
    MARKDOWN4      NUMBER(14,4),
    MARKDOWN5      NUMBER(14,4),
    CPI            NUMBER(14,6),
    UNEMPLOYMENT   NUMBER(10,4),
    ISHOLIDAY      BOOLEAN
)
COMMENT = 'Raw store-date operational and economic source data';


-- =============================================================================
-- 3. Deterministic reload
-- =============================================================================

TRUNCATE TABLE DEPARTMENT_RAW;
TRUNCATE TABLE STORES_RAW;
TRUNCATE TABLE FACT_RAW;


-- =============================================================================
-- 4. Load source files
-- =============================================================================

COPY INTO DEPARTMENT_RAW
FROM @AWS_S3_STAGE/department.csv
FILE_FORMAT = (FORMAT_NAME = CSV_FORMAT)
ON_ERROR = 'ABORT_STATEMENT';


COPY INTO STORES_RAW
FROM @AWS_S3_STAGE/stores.csv
FILE_FORMAT = (FORMAT_NAME = CSV_FORMAT)
ON_ERROR = 'ABORT_STATEMENT';


COPY INTO FACT_RAW
FROM @AWS_S3_STAGE/fact.csv
FILE_FORMAT = (FORMAT_NAME = CSV_FORMAT)
ON_ERROR = 'ABORT_STATEMENT';


-- =============================================================================
-- 5. Post-load verification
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
Expected row counts:
    DEPARTMENT_RAW = 421570
    STORES_RAW     = 45
    FACT_RAW       = 8190

Next step:
    Run sql/04_source_validation.sql
*/