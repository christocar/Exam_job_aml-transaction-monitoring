-- 05_counterparties_per_account
-- How many different receivers each sender has (fan-out) and how many
-- different senders each receiver has (fan-in), over all accounts and
-- without the labels. The rule thresholds were set near the 99th
-- percentile (decision 012). Same filters as the rules: no self-transfers,
-- no exact duplicates.
-- Run: see docs/data_profiling.md

with transactions as (

    select from_account_key, to_account_key
    from {{ ref('fct_transactions') }}
    where not is_self_transfer
      and not is_exact_duplicate

),

receivers_per_sender as (

    select count(distinct to_account_key) as counterparties
    from transactions
    group by from_account_key

),

senders_per_receiver as (

    select count(distinct from_account_key) as counterparties
    from transactions
    group by to_account_key

),

distributions as (

    select 'receivers per sender (fan-out)' as measure,
           count(*) as accounts,
           approx_quantiles(counterparties, 1000) as q
    from receivers_per_sender
    union all
    select 'senders per receiver (fan-in)',
           count(*),
           approx_quantiles(counterparties, 1000)
    from senders_per_receiver

)

select
    measure,
    accounts,
    q[offset(500)]  as median,
    q[offset(900)]  as p90,
    q[offset(990)]  as p99,
    q[offset(999)]  as p99_9,
    q[offset(1000)] as maximum

from distributions
