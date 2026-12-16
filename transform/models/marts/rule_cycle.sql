{#
    rule_cycle
    Grain: one row per account that is part of at least one cycle.
    Cycle: money moves from an account through one or two other accounts
    and back again (A -> B -> A or A -> B -> C -> A), in time order and
    within var('cycle_max_days') days.
    To keep the self-joins affordable, transactions between the same two
    accounts are first collapsed into one edge with its first and last
    time. Cycles longer than 3 hops are out of scope.
    Self-transfers and flagged exact duplicates are excluded.
#}

with edges as (

    select
        from_account_key        as src,
        to_account_key          as dst,
        min(transaction_at)     as first_at,
        max(transaction_at)     as last_at
    from {{ ref('fct_transactions') }}
    where not is_self_transfer
      and not is_exact_duplicate
    group by from_account_key, to_account_key

),

-- A -> B -> A
two_hop as (

    select
        e1.src              as account_a,
        e1.dst              as account_b,
        cast(null as string) as account_c,
        2                   as cycle_length,
        e1.first_at         as cycle_start_at,
        e2.last_at          as cycle_end_at
    from edges as e1
    inner join edges as e2
        on  e1.dst = e2.src
        and e2.dst = e1.src
    where e2.last_at >= e1.first_at
      and datetime_diff(e2.last_at, e1.first_at, day) <= {{ var('cycle_max_days') }}

),

-- A -> B -> C -> A
three_hop as (

    select
        e1.src              as account_a,
        e1.dst              as account_b,
        e2.dst              as account_c,
        3                   as cycle_length,
        e1.first_at         as cycle_start_at,
        e3.last_at          as cycle_end_at
    from edges as e1
    inner join edges as e2
        on e1.dst = e2.src
    inner join edges as e3
        on  e2.dst = e3.src
        and e3.dst = e1.src
    where e2.last_at >= e1.first_at
      and e3.last_at >= e2.first_at
      and datetime_diff(e3.last_at, e1.first_at, day) <= {{ var('cycle_max_days') }}

),

cycles as (

    select * from two_hop
    union all
    select * from three_hop

),

cycle_members as (

    select account_a as account_key, cycle_length, cycle_start_at, cycle_end_at from cycles
    union all
    select account_b, cycle_length, cycle_start_at, cycle_end_at from cycles
    union all
    select account_c, cycle_length, cycle_start_at, cycle_end_at from cycles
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
