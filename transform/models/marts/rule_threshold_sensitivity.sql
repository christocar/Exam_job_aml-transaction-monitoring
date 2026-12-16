{#
    rule_threshold_sensitivity
    Grain: one row per detection rule and threshold value.
    Shows how precision and pattern recall change when a rule's threshold
    changes, using the same filters and the same ground truth as
    rule_evaluation:
    - FAN-OUT and FAN-IN: minimum number of different counterparties, 3-25.
    - CYCLE: maximum number of days for a cycle to close, 1 to
      var('cycle_max_days'). Longer windows would need a new cycle search.
    is_current marks the thresholds the rules use today. The singular test
    assert_threshold_sensitivity_matches_rules checks that those rows give
    the same result as rule_evaluation.
    Used for the threshold analysis in the report and the threshold slider
    in the dashboard.
#}

with transactions as (

    select
        from_account_key,
        to_account_key
    from {{ ref('fct_transactions') }}
    where not is_self_transfer
      and not is_exact_duplicate

),

out_degree as (

    select from_account_key as account_key, count(distinct to_account_key) as counterparty_count
    from transactions
    group by from_account_key

),

in_degree as (

    select to_account_key as account_key, count(distinct from_account_key) as counterparty_count
    from transactions
    group by to_account_key

),

counterparty_thresholds as (

    select threshold from unnest(generate_array(3, 25)) as threshold

),

day_thresholds as (

    select threshold from unnest(generate_array(1, {{ var('cycle_max_days') }})) as threshold

),

-- Every account each rule would flag at each threshold
cycle_members as (

    select account_a as account_key, datetime_diff(cycle_end_at, cycle_start_at, day) as cycle_days
    from {{ ref('rule_cycle_paths') }}
    union all
    select account_b, datetime_diff(cycle_end_at, cycle_start_at, day)
    from {{ ref('rule_cycle_paths') }}
    union all
    select account_c, datetime_diff(cycle_end_at, cycle_start_at, day)
    from {{ ref('rule_cycle_paths') }}
    where account_c is not null

),

flags as (

    select 'FAN-OUT' as rule_name, t.threshold, o.account_key
    from out_degree as o
    inner join counterparty_thresholds as t
        on o.counterparty_count >= t.threshold

    union all

    select 'FAN-IN', t.threshold, i.account_key
    from in_degree as i
    inner join counterparty_thresholds as t
        on i.counterparty_count >= t.threshold

    union all

    select distinct 'CYCLE', t.threshold, m.account_key
    from cycle_members as m
    inner join day_thresholds as t
        on m.cycle_days <= t.threshold

),

precision_part as (

    select
        f.rule_name,
        f.threshold,
        count(*)                                    as flagged_accounts,
        countif(g.account_key is not null)          as flagged_laundering_accounts
    from flags as f
    left join {{ ref('ground_truth_accounts') }} as g using (account_key)
    group by f.rule_name, f.threshold

),

recall_part as (

    select
        f.rule_name,
        f.threshold,
        count(*)                                    as pattern_accounts_flagged
    from flags as f
    inner join {{ ref('ground_truth_pattern_accounts') }} as p
        on  p.account_key = f.account_key
        and p.rule_name = f.rule_name
    group by f.rule_name, f.threshold

),

pattern_totals as (

    select rule_name, count(*) as pattern_accounts
    from {{ ref('ground_truth_pattern_accounts') }}
    group by rule_name

),

base as (

    select
        safe_divide(
            (select count(*) from {{ ref('ground_truth_accounts') }}),
            (select count(*) from {{ ref('dim_accounts') }})
        )                                           as base_rate

)

select
    p.rule_name,
    p.threshold,
    case p.rule_name
        when 'FAN-OUT' then p.threshold = {{ var('fan_out_min_counterparties') }}
        when 'FAN-IN' then p.threshold = {{ var('fan_in_min_counterparties') }}
        when 'CYCLE' then p.threshold = {{ var('cycle_max_days') }}
    end                                                                         as is_current,
    p.flagged_accounts,
    p.flagged_laundering_accounts,
    round(safe_divide(p.flagged_laundering_accounts, p.flagged_accounts), 4)    as precision,
    t.pattern_accounts,
    coalesce(r.pattern_accounts_flagged, 0)                                     as pattern_accounts_flagged,
    round(safe_divide(coalesce(r.pattern_accounts_flagged, 0), t.pattern_accounts), 4) as pattern_recall,
    round(
        safe_divide(safe_divide(p.flagged_laundering_accounts, p.flagged_accounts), b.base_rate),
        1
    )                                                                           as lift

from precision_part as p
left join recall_part as r using (rule_name, threshold)
left join pattern_totals as t using (rule_name)
cross join base as b
