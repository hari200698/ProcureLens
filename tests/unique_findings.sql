select case_id, reason from {{ ref('mart_exceptions') }} group by case_id, reason having count(*)>1
