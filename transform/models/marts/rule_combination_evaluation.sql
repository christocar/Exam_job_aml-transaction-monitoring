{#
    rule_combination_evaluation
    Grain: one row per combination of detection rules that flagged an account,
    for example 'FAN-IN+CYCLE'.
    Measures how often accounts with each combination are involved in
    laundering (precision) and how much better that is than chance (lift).
    mart_account_risk uses the precision as the expected hit rate of an
    account, so the work list can be ordered by measured evidence instead
    of only by the number of rules. risk_level follows from the precision:
    High at var('risk_high_min_hit_rate') or more, Medium at
    var('risk_medium_min_hit_rate') or more, otherwise Low.
    Hub accounts (account_activity) are left out: an account with thousands
    of transactions touches at least one laundering transaction by chance,
    which would inflate the hit rates (decision 015).
    Note: the hit rates are measured on the same data they are applied to
    (in-sample). A bank would calibrate them on historical investigations
    and check them on new data (decision 013).
#}

with flags as (

    select account_key, rule_name from {{ ref('rule_fan_out') }}
    union all
    select account_key, rule_name from {{ ref('rule_fan_in') }}
    union all
    select account_key, rule_name from {{ ref('rule_cycle') }}

),

flagged_accounts as (

    select
        account_key,
        logical_or(rule_name = 'FAN-OUT')   as is_fan_out,
        logical_or(rule_name = 'FAN-IN')    as is_fan_in,
        logical_or(rule_name = 'CYCLE')     as is_cycle
    from flags
    group by account_key

),

combinations as (

    select
        f.account_key,
        -- array_to_string skips nulls, so only the triggered rules are joined
        array_to_string(
            [
                if(f.is_fan_out, 'FAN-OUT', null),
                if(f.is_fan_in, 'FAN-IN', null),
                if(f.is_cycle, 'CYCLE', null)
            ],
            '+'
        )                                               as rule_combination,
        f.is_fan_out,
        f.is_fan_in,
        f.is_cycle,
        g.account_key is not null                       as is_laundering_account
    from flagged_accounts as f
    inner join {{ ref('account_activity') }} as a using (account_key)
    left join {{ ref('ground_truth_accounts') }} as g using (account_key)
    where not a.is_hub

),

base as (

    select
        safe_divide(
            (select count(*) from {{ ref('ground_truth_accounts') }}),
            (select count(*) from {{ ref('dim_accounts') }})
        )                                               as base_rate

),

evaluated as (

    select
        c.rule_combination,
        c.is_fan_out,
        c.is_fan_in,
        c.is_cycle,
        cast(c.is_fan_out as int64)
            + cast(c.is_fan_in as int64)
            + cast(c.is_cycle as int64)                     as rule_count,
        count(*)                                            as flagged_accounts,
        countif(c.is_laundering_account)                    as flagged_laundering_accounts,
        round(safe_divide(countif(c.is_laundering_account), count(*)), 4)                  as precision,
        round(safe_divide(safe_divide(countif(c.is_laundering_account), count(*)), b.base_rate), 1) as lift

    from combinations as c
    cross join base as b
    group by c.rule_combination, c.is_fan_out, c.is_fan_in, c.is_cycle, b.base_rate

)

select
    *,
    case
        when precision >= {{ var('risk_high_min_hit_rate') }} then 'High'
        when precision >= {{ var('risk_medium_min_hit_rate') }} then 'Medium'
        else 'Low'
    end                                                 as risk_level

from evaluated
