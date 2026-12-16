{#
    rule_evaluation
    Grain: one row per detection rule.
    Evaluates each rule at account level against the ground truth:
    - precision: share of flagged accounts involved in laundering
    - pattern recall: share of the rule's own pattern accounts that were flagged
    - lift: precision divided by the base rate of laundering accounts
    An account counts as involved in laundering if it sent or received
    at least one transaction labelled as laundering. This is the only
    model that uses the ground truth.
#}

with fct as (

    select * from {{ ref('fct_transactions') }}

),

laundering_accounts as (

    select from_account_key as account_key from fct where is_laundering
    union distinct
    select to_account_key from fct where is_laundering

),

pattern_transactions as (

    select
        a.pattern_type,
        t.from_account_key,
        t.to_account_key
    from {{ ref('brg_pattern_transactions') }} as b
    inner join fct as t using (transaction_id)
    inner join {{ ref('dim_laundering_attempts') }} as a using (attempt_id)

),

-- The accounts each rule is meant to find
pattern_accounts as (

    select 'FAN-OUT' as rule_name, from_account_key as account_key
    from pattern_transactions where pattern_type = 'FAN-OUT'
    union distinct
    select 'FAN-IN', to_account_key
    from pattern_transactions where pattern_type = 'FAN-IN'
    union distinct
    select 'CYCLE', from_account_key
    from pattern_transactions where pattern_type = 'CYCLE'
    union distinct
    select 'CYCLE', to_account_key
    from pattern_transactions where pattern_type = 'CYCLE'

),

flags as (

    select account_key, rule_name from {{ ref('rule_fan_out') }}
    union all
    select account_key, rule_name from {{ ref('rule_fan_in') }}
    union all
    select account_key, rule_name from {{ ref('rule_cycle') }}

),

base as (

    select
        (select count(*) from laundering_accounts)                     as laundering_accounts_total,
        (select count(*) from {{ ref('dim_accounts') }})                as accounts_total

),

precision_per_rule as (

    select
        f.rule_name,
        count(*)                                    as flagged_accounts,
        countif(l.account_key is not null)          as flagged_laundering_accounts
    from flags as f
    left join laundering_accounts as l using (account_key)
    group by f.rule_name

),

recall_per_rule as (

    select
        p.rule_name,
        count(*)                                    as pattern_accounts,
        countif(f.account_key is not null)          as pattern_accounts_flagged
    from pattern_accounts as p
    left join flags as f
        on  f.account_key = p.account_key
        and f.rule_name = p.rule_name
    group by p.rule_name

)

select
    p.rule_name,
    p.flagged_accounts,
    p.flagged_laundering_accounts,
    round(safe_divide(p.flagged_laundering_accounts, p.flagged_accounts), 4)        as precision,
    r.pattern_accounts,
    r.pattern_accounts_flagged,
    round(safe_divide(r.pattern_accounts_flagged, r.pattern_accounts), 4)           as pattern_recall,
    round(safe_divide(b.laundering_accounts_total, b.accounts_total), 4)            as base_rate,
    round(
        safe_divide(
            safe_divide(p.flagged_laundering_accounts, p.flagged_accounts),
            safe_divide(b.laundering_accounts_total, b.accounts_total)
        ),
        1
    )                                                                               as lift

from precision_per_rule as p
left join recall_per_rule as r using (rule_name)
cross join base as b
