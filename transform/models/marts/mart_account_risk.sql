{#
    mart_account_risk
    Grain: one row per account flagged by at least one detection rule.
    Combines the rules into one risk view for the dashboard.
    risk_score = number of rules triggered (1-3).
    expected_hit_rate is the measured precision of the account's rule
    combination, and risk_level is the level of that combination. Both
    come from rule_combination_evaluation (decision 013). priority_rank orders the
    work list: highest expected hit rate first, then the strongest signal
    (most counterparties, shortest cycle). Rank 1 is reviewed first.
    Hub accounts (account_activity.is_hub) get risk_level 'Hub', no expected
    hit rate and the last places in the work list: their hit rate would only
    reflect their size, and they need other review methods (decision 015).
    Personal data is pseudonymized: the holder name is dropped, holder
    and account get salted SHA-256 references, and the account number
    is masked. The salt is read from the DBT_PSEUDONYM_SALT environment
    variable (kept in the gitignored .env file) and has no default: dbt
    stops with an error if it is missing, so the references can never be
    built with a salt that is public in the code (decision 016).
#}

{% set salt = env_var('DBT_PSEUDONYM_SALT') %}

with fan_out as (

    select account_key, counterparty_count from {{ ref('rule_fan_out') }}

),

fan_in as (

    select account_key, counterparty_count from {{ ref('rule_fan_in') }}

),

cycle as (

    select account_key, shortest_cycle_length from {{ ref('rule_cycle') }}

),

flagged_accounts as (

    select account_key from fan_out
    union distinct
    select account_key from fan_in
    union distinct
    select account_key from cycle

),

combined as (

    select
        f.account_key,
        a.entity_id,
        a.account_id,
        a.entity_type,
        b.bank_name,
        fo.account_key is not null          as is_fan_out,
        fi.account_key is not null          as is_fan_in,
        cy.account_key is not null          as is_cycle,
        fo.counterparty_count               as fan_out_receivers,
        fi.counterparty_count               as fan_in_senders,
        cy.shortest_cycle_length,
        act.transaction_count,
        act.is_hub
    from flagged_accounts as f
    inner join {{ ref('dim_accounts') }} as a using (account_key)
    inner join {{ ref('dim_banks') }} as b using (bank_id)
    inner join {{ ref('account_activity') }} as act using (account_key)
    left join fan_out as fo using (account_key)
    left join fan_in as fi using (account_key)
    left join cycle as cy using (account_key)

),

scored as (

    select
        *,
        cast(is_fan_out as int64)
            + cast(is_fan_in as int64)
            + cast(is_cycle as int64)       as risk_score,
        -- Same key as in rule_combination_evaluation
        array_to_string(
            [
                if(is_fan_out, 'FAN-OUT', null),
                if(is_fan_in, 'FAN-IN', null),
                if(is_cycle, 'CYCLE', null)
            ],
            '+'
        )                                   as rule_combination
    from combined

),

prioritized as (

    select
        s.*,
        if(s.is_hub, null, e.precision)     as expected_hit_rate,
        if(s.is_hub, 'Hub', e.risk_level)   as risk_level,
        row_number() over (
            order by
                s.is_hub,
                e.precision desc,
                s.risk_score desc,
                coalesce(s.fan_out_receivers, 0) + coalesce(s.fan_in_senders, 0) desc,
                coalesce(s.shortest_cycle_length, 99) asc,
                s.account_key
        )                                   as priority_rank
    from scored as s
    -- Left join: a combination seen only among hub accounts has no evaluation.
    left join {{ ref('rule_combination_evaluation') }} as e using (rule_combination)

)

select
    account_key,
    concat('ACC-', upper(substr(to_hex(sha256(concat('{{ salt }}', account_key))), 1, 12)))   as account_ref,
    concat('HOLDER-', upper(substr(to_hex(sha256(concat('{{ salt }}', entity_id))), 1, 12)))  as holder_ref,
    concat('****', right(account_id, 4))                                                     as account_id_masked,
    entity_type,
    bank_name,
    is_fan_out,
    is_fan_in,
    is_cycle,
    fan_out_receivers,
    fan_in_senders,
    shortest_cycle_length,
    risk_score,
    risk_level,
    rule_combination,
    expected_hit_rate,
    transaction_count,
    is_hub,
    priority_rank

from prioritized
