select
    store,
    dept,
    date as store_date,
    weekly_sales,
    isholiday as is_holiday
from {{ source('walmart_bronze', 'department_raw') }}
