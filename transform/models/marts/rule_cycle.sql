{#
    rule_cycle
    Grain: one row per account that is part of at least one cycle.
    Cycle: money moves from an account through one or two other accounts
    and back again (A -> B -> A or A -> B -> C -> A), in time order and
    within var('cycle_max_days') days.
    The cycle search itself lives in rule_cycle_paths. This model rolls
    the paths up to one row per member account.
#}

with cycle_members as (

    select account_a as account_key, cycle_length, cycle_start_at, cycle_end_at
    from {{ ref('rule_cycle_paths') }}
    union all
    select account_b, cycle_length, cycle_start_at, cycle_end_at
    from {{ ref('rule_cycle_paths') }}
    union all
    select account_c, cycle_length, cycle_start_at, cycle_end_at
    from {{ ref('rule_cycle_paths') }}
    where account_c is not null

)

select
    account_key,
    'CYCLE'                 as rule_name,
    min(cycle_length)       as shortest_cycle_length,
    count(*)                as cycle_path_count,
    min(cycle_start_at)     as first_transaction_at,
    max(cycle_end_at)       as last_transaction_at

from cycle_members
group by account_key