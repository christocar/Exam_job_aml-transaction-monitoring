{#
    flagged_transactions
    Grain: one row per flagged account, rule and transaction.
    The transactions that made a detection rule flag an account, using
    the same filters as the rules (no self-transfers, no exact duplicates):
    - FAN-OUT: all outgoing transactions of an account flagged by rule_fan_out.
    - FAN-IN:  all incoming transactions of an account flagged by rule_fan_in.
    - CYCLE:   all transactions on the edges of every cycle path the account
               is part of, within the time window of that path.
    One transaction can appear under several rules for the same account.
    Used by the dashboard to show how many transactions, and how much
    money per currency, lie behind a flag. Clustered by account, since the
    dashboard always reads one account at a time.
#}

{{
    config(
        cluster_by=['account_key']
    )
}}

with transactions as (

    select
        transaction_id,
        transaction_at,
        from_account_key,
        to_account_key,
        amount_paid,
        paid_currency_key
    from {{ ref('fct_transactions') }}
    where not is_self_transfer
      and not is_exact_duplicate

),

fan_out as (

    select r.account_key, r.rule_name, t.*
    from {{ ref('rule_fan_out') }} as r
    inner join transactions as t
        on t.from_account_key = r.account_key

),

fan_in as (

    select r.account_key, r.rule_name, t.*
    from {{ ref('rule_fan_in') }} as r
    inner join transactions as t
        on t.to_account_key = r.account_key

),

-- Every edge (sender -> receiver) of every cycle path.
path_edges as (

    select cycle_path_id, account_a as src, account_b as dst, cycle_start_at, cycle_end_at
    from {{ ref('rule_cycle_paths') }}
    union all
    select cycle_path_id, account_b, coalesce(account_c, account_a), cycle_start_at, cycle_end_at
    from {{ ref('rule_cycle_paths') }}
    union all
    select cycle_path_id, account_c, account_a, cycle_start_at, cycle_end_at
    from {{ ref('rule_cycle_paths') }}
    where account_c is not null

),

-- Every account that is part of each cycle path.
path_members as (

    select cycle_path_id, account_a as account_key from {{ ref('rule_cycle_paths') }}
    union all
    select cycle_path_id, account_b from {{ ref('rule_cycle_paths') }}
    union all
    select cycle_path_id, account_c from {{ ref('rule_cycle_paths') }}
    where account_c is not null

),

cycle as (

    select distinct m.account_key, 'CYCLE' as rule_name, t.*
    from path_members as m
    inner join path_edges as e
        on e.cycle_path_id = m.cycle_path_id
    inner join transactions as t
        on  t.from_account_key = e.src
        and t.to_account_key = e.dst
        and t.transaction_at between e.cycle_start_at and e.cycle_end_at

)

select * from fan_out
union all
select * from fan_in
union all
select * from cycle
