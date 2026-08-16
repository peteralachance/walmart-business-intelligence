select
    store,
    type as store_type,
    size as store_size
from {{ source('walmart_bronze', 'stores_raw') }}