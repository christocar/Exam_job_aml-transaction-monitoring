{#
    dim_date
    Grain: one row per calendar day.
    Generated from the first to the last transaction date, so every day
    in the data period exists even if it has no transactions.
#}

with date_range as (

    select
        min(date(transaction_at)) as start_date,
        max(date(transaction_at)) as end_date
    from {{ ref('stg_transactions') }}

),

dates as (

    select date_key
    from date_range,
    unnest(generate_date_array(start_date, end_date)) as date_key

)

select
    date_key,
    extract(year from date_key)                   as year,
    extract(month from date_key)                  as month,
    extract(day from date_key)                    as day_of_month,
    -- BigQuery convention: 1 = Sunday, 7 = Saturday
    extract(dayofweek from date_key)              as day_of_week,
    format_date('%A', date_key)                   as day_name,
    extract(dayofweek from date_key) in (1, 7)    as is_weekend

from dates