{{
    config(
        materialized='incremental',
        unique_key='store_dept_key',
        incremental_strategy='merge',
        merge_exclude_columns=['insert_date']
    )
}}

select
    md5(
        cast(store_id as varchar)
        || '|'
        || cast(dept_id as varchar)
    ) as store_dept_key,

    store_id,
    dept_id,
    store_type,
    store_size,

    current_timestamp() as insert_date,
    current_timestamp() as update_date

from {{ ref('int_store_dimension') }}
