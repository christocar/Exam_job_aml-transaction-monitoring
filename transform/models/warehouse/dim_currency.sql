with currencies as (

    select payment_currency as currency_key
    from {{ ref('stg_transactions') }}

    union distinct

    select receiving_currency as currency_key
    from {{ ref('stg_transactions') }}

)

select
    currency_key,
    currency_key = 'Bitcoin' as is_crypto

from currencies