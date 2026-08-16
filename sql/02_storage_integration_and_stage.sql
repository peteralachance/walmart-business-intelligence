/*
===============================================================================
IMPORTANT: 
Replace the placeholder AWS account and bucket values before executing
this script in your own Snowflake environment.
===============================================================================

Walmart Business Intelligence
Snowflake Storage Integration and External Stage

Author:
    Peter Lachance

Purpose:
    Configure secure access from Snowflake to Amazon S3 and create the
    external stage used to ingest the Walmart source CSV files.

Required user substitutions:
    <YOUR_AWS_ACCOUNT_ID>
    <YOUR_BUCKET_NAME>

Expected S3 source path:
    s3://<YOUR_BUCKET_NAME>/source/

Source files:
    stores.csv
    department.csv
    fact.csv

===============================================================================
*/


-- =============================================================================
-- 1. Administrative and database context
-- =============================================================================

USE ROLE ACCOUNTADMIN;
USE WAREHOUSE WALMART_BI_WH;
USE DATABASE WALMART_BI_DB;
USE SCHEMA BRONZE;


-- =============================================================================
-- 2. CSV file format
-- =============================================================================

CREATE FILE FORMAT IF NOT EXISTS CSV_FORMAT
    TYPE = CSV
    FIELD_OPTIONALLY_ENCLOSED_BY = '"'
    SKIP_HEADER = 1
    NULL_IF = ('', 'NULL', 'NA')
    ERROR_ON_COLUMN_COUNT_MISMATCH = TRUE
    COMMENT = 'CSV format for Walmart Business Intelligence source files';


-- =============================================================================
-- 3. Secure Amazon S3 storage integration
-- =============================================================================

CREATE STORAGE INTEGRATION IF NOT EXISTS WALMART_S3_INTEGRATION
    TYPE = EXTERNAL_STAGE
    STORAGE_PROVIDER = 'S3'
    ENABLED = TRUE
    STORAGE_AWS_ROLE_ARN =
        'arn:aws:iam::<YOUR_AWS_ACCOUNT_ID>:role/SnowflakeWalmartS3Role'
    STORAGE_ALLOWED_LOCATIONS =
        ('s3://<YOUR_BUCKET_NAME>/source/')
    COMMENT =
        'Read-only Snowflake integration for Walmart BI source data';


/*
FIRST-TIME CONFIGURATION ONLY

After creating the integration for the first time, run:

    DESC INTEGRATION WALMART_S3_INTEGRATION;

Use the returned values:

    STORAGE_AWS_IAM_USER_ARN
    STORAGE_AWS_EXTERNAL_ID

to configure the AWS IAM role trust relationship.

Do not recreate the integration once the AWS trust relationship is working,
because recreating it can change the Snowflake-generated integration identity.
*/


-- =============================================================================
-- 4. External stage
-- =============================================================================

CREATE STAGE IF NOT EXISTS AWS_S3_STAGE
    URL = 's3://<YOUR_BUCKET_NAME>/source/'
    STORAGE_INTEGRATION = WALMART_S3_INTEGRATION
    FILE_FORMAT = CSV_FORMAT
    COMMENT = 'External stage for Walmart BI source CSV files';


-- =============================================================================
-- 5. Verification
-- =============================================================================

DESC FILE FORMAT CSV_FORMAT;

DESC INTEGRATION WALMART_S3_INTEGRATION;

DESC STAGE WALMART_BI_DB.BRONZE.AWS_S3_STAGE;

LIST @AWS_S3_STAGE;


/*
Expected files:
    department.csv
    fact.csv
    stores.csv

Next step:
    Run sql/03_bronze_tables_and_load.sql
*/