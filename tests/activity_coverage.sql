select 1 as no_usable_data
where not exists (select 1 from {{ ref('stg_events') }} where kind='create' and amount_cents is not null)
or not exists (select 1 from {{ ref('stg_events') }} where kind='ir' and amount_cents is not null)
or exists (select 1 from {{ ref('stg_events') }} where policy='unknown')
