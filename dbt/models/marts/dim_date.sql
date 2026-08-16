{{
    config(
        materialized='incremental',
        unique_key='date_id',
        incremental_strategy='merge',
        merge_exclude_columns=['insert_date']
    )
}}

select
    date_id,
    store_date,
    is_holiday,
    current_timestamp() as insert_date,
    current_timestamp() as update_date

from {{ ref('int_date_dimension') }}
