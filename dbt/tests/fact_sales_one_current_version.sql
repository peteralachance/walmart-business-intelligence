select
    fact_key,
    count_if(vrsn_end_date is null) as current_version_count
from {{ ref('fact_sales') }}
group by fact_key
having count_if(vrsn_end_date is null) != 1