/*
===============================================================================
Walmart Business Intelligence
Snowflake Environment Setup

Author:
    Peter Lachance

Purpose:
    Create the core Snowflake environment for the Walmart Business
    Intelligence project.

Objects created:
    WALMART_BI_WH
    WALMART_BI_DB
    WALMART_BI_DB.BRONZE
    WALMART_BI_DB.SILVER
    WALMART_BI_DB.GOLD

Design principles:
    - Safe to rerun without replacing the database or schemas.
    - Uses an X-Small warehouse with automatic suspension for cost control.
    - Separates raw, transformed, and analytical data into Bronze, Silver,
      and Gold layers.
===============================================================================
*/


-- =============================================================================
-- 1. Administrative context
-- =============================================================================

USE ROLE ACCOUNTADMIN;


-- =============================================================================
-- 2. Virtual warehouse
-- =============================================================================

CREATE WAREHOUSE IF NOT EXISTS WALMART_BI_WH
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE
    COMMENT = 'Compute warehouse for the Walmart Business Intelligence project';

-- Reapply cost-control settings if the warehouse already exists.
ALTER WAREHOUSE WALMART_BI_WH SET
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE;

USE WAREHOUSE WALMART_BI_WH;


-- =============================================================================
-- 3. Database
-- =============================================================================

CREATE DATABASE IF NOT EXISTS WALMART_BI_DB
    COMMENT = 'Business intelligence database for Walmart sales analysis';

USE DATABASE WALMART_BI_DB;


-- =============================================================================
-- 4. Layered schemas
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS BRONZE
    COMMENT = 'Raw source data ingested from Amazon S3';

CREATE SCHEMA IF NOT EXISTS SILVER
    COMMENT = 'dbt staging and intermediate transformation models';

CREATE SCHEMA IF NOT EXISTS GOLD
    COMMENT = 'Business-facing dimensional and historical analytical models';


-- =============================================================================
-- 5. Verification
-- =============================================================================

SHOW SCHEMAS IN DATABASE WALMART_BI_DB;

SHOW WAREHOUSES LIKE 'WALMART_BI_WH';


/*
Next step:
    Run sql/02_storage_integration_and_stage.sql
*/