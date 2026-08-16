{{
    config(
        materialized='table'
    )
}}

select
    fact_key,

    store as store_id,
    dept as dept_id,
    date_id,

    store_size,

    weekly_sales as store_weekly_sales,
    fuel_price,
    temperature as store_temperature,
    unemployment,
    cpi,

    markdown1,
    markdown2,
    markdown3,
    markdown4,
    markdown5,

    dbt_valid_from as vrsn_start_date,
    dbt_valid_to as vrsn_end_date,

    dbt_valid_from as insert_date,
    coalesce(dbt_valid_to, dbt_updated_at) as update_date

from {{ ref('sales_fact_snapshot') }}
