with payment_formats as (

    select distinct payment_format as payment_format_key
    from {{ ref('stg_transactions') }}

)

select
    payment_format_key,
    payment_format_key = 'Cash'    as is_cash,
    payment_format_key = 'Bitcoin' as is_crypto

from payment_formats