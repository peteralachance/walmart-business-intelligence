select
    f.store_id,
    f.dept_id
from {{ ref('fact_sales') }} f

left join {{ ref('dim_store') }} d
    on f.store_id = d.store_id
   and f.dept_id = d.dept_id

where d.store_dept_key is null
