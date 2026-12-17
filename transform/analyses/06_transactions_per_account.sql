-- 06_transactions_per_account
-- How many transactions each account takes part in (in and out). A few
-- accounts are orders of magnitude larger than the rest and behave like
-- payment hubs. Led to decision 015 (hub accounts shown separately).
-- Run: see docs/data_profiling.md

with activity as (

    select transaction_count from {{ ref('account_activity') }}

),

distribution as (

    select
        count(*)                                        as accounts,
        approx_quantiles(transaction_count, 1000)       as q,
        countif(transaction_count >= 1000)              as accounts_with_1000_or_more,
        min(if(transaction_count >= 1000, transaction_count, null))
                                                        as smallest_of_those
    from activity

)

select
    accounts,
    q[offset(500)]  as median,
    q[offset(990)]  as p99,
    q[offset(999)]  as p99_9,
    q[offset(1000)] as maximum,
    accounts_with_1000_or_more,
    smallest_of_those

from distribution
