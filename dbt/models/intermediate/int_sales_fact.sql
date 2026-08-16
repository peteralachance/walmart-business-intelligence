with sales as (

    select
        store,
        dept,
        store_date,
        weekly_sales,
        is_holiday
    from {{ ref('stg_department') }}

),

features as (

    select
        store,
        store_date,
        temperature,
        fuel_price,
        markdown1,
        markdown2,
        markdown3,
        markdown4,
        markdown5,
        cpi,
        unemployment,
        is_holiday
    from {{ ref('stg_fact') }}

),

stores as (

    select
        store,
        store_type,
        store_size
    from {{ ref('stg_store') }}

)

select
    md5(
        cast(s.store as varchar)
        || '|'
        || cast(s.dept as varchar)
        || '|'
        || cast(to_number(to_char(s.store_date, 'YYYYMMDD')) as varchar)
    ) as fact_key,
    s.store,
    s.dept,
    to_number(to_char(s.store_date, 'YYYYMMDD')) as date_id,
    s.store_date,
    s.weekly_sales,
    f.temperature,
    f.fuel_price,
    f.markdown1,
    f.markdown2,
    f.markdown3,
    f.markdown4,
    f.markdown5,
    f.cpi,
    f.unemployment,

    s.is_holiday,

    st.store_type,
    st.store_size

from sales s

left join features f
    on s.store = f.store
   and s.store_date = f.store_date

left join stores st
    on s.store = st.store
