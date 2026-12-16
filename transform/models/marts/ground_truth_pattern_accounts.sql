{#
    ground_truth_pattern_accounts
    Grain: one row per detection rule and account that took part in a
    laundering attempt of the pattern the rule is meant to find.
    - FAN-OUT: senders in FAN-OUT attempts
    - FAN-IN:  receivers in FAN-IN attempts
    - CYCLE:   senders and receivers in CYCLE attempts
    Built from the laundering attempts in the warehouse, so it is ground
    truth: only evaluation models may use it, never the detection rules.
    Used to measure pattern recall.
#}

with pattern_transactions as (

    select
        a.pattern_type,
        t.from_account_key,
        t.to_account_key
    from {{ ref('brg_pattern_transactions') }} as b
    inner join {{ ref('fct_transactions') }} as t using (transaction_id)
    inner join {{ ref('dim_laundering_attempts') }} as a using (attempt_id)

)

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
