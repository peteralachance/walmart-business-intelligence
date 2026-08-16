with store_departments as (

    select distinct
        store,
        dept
    from {{ ref('stg_department') }}

),

stores as (

    select
        store,
        store_type,
        store_size
    from {{ ref('stg_store') }}

)

select
    sd.store as store_id,
    sd.dept as dept_id,
    s.store_type,
    s.store_size
from store_departments sd
left join stores s
    on sd.store = s.store
    