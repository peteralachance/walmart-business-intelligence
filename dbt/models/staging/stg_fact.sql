select
    store,
    date as store_date,
    temperature,
    fuel_price,
    markdown1,
    markdown2,
    markdown3,
    markdown4,
    markdown5,
    cpi,
    unemployment,
    isholiday as is_holiday
from {{ source('walmart_bronze', 'fact_raw') }}
