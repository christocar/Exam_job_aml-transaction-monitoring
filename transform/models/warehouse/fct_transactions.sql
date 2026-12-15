{#
    fct_transactions
    Grain: one row per transaction.
    Center of the star schema. Clustered by account so detection rules
    that search per account read less data.
    Not partitioned: the BigQuery sandbox expires partitions 60 days
    after their date, and the source data is from 2022 (decision 011).
    is_laundering is the source label and is used only for evaluation,
    never as input to detection rules.
#}

{{
    config(
        cluster_by=['from_account_key', 'to_account_key']
    )
}}

select
    transaction_id,
    transaction_at,
    date(transaction_at)                        as date_key,
    extract(hour from transaction_at)           as transaction_hour,
    from_account_key,
    to_account_key,
    payment_format                              as payment_format_key,
    payment_currency                            as paid_currency_key,
    receiving_currency                          as received_currency_key,
    amount_paid,
    amount_received,
    from_account_key = to_account_key           as is_self_transfer,
    payment_currency != receiving_currency      as is_cross_currency,
    is_exact_duplicate,
    is_laundering

from {{ ref('stg_transactions') }}
