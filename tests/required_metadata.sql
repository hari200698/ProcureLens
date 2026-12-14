select event_id from {{ ref('stg_events') }}
where case_id is null or activity is null or ordinal<1 or arrived<1 or policy='unknown'
   or company_id is null or vendor_id is null or occurred_at is null
