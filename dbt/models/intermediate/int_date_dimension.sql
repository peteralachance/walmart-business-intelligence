with all_dates as (

    select
        store_date,
        is_holiday
    from {{ ref('stg_department') }}

    union all

    select
        store_date,
        is_holiday
    from {{ ref('stg_fact') }}

),

deduplicated as (

    select
        store_date,
        max(is_holiday) as is_holiday
    from all_dates
    group by store_date

)

select
    to_number(to_char(store_date, 'YYYYMMDD')) as date_id,
    store_date,
    is_holiday
from deduplicated
