{#
    ground_truth_accounts
    Grain: one row per account involved in laundering.
    An account counts as involved if it sent or received at least one
    transaction labelled as laundering. This is the only model that reads
    the laundering labels; only evaluation models (rule_evaluation,
    rule_combination_evaluation) may use it. Detection rules never do.
#}

select from_account_key as account_key
from {{ ref('fct_transactions') }}
where is_laundering

union distinct

select to_account_key
from {{ ref('fct_transactions') }}
where is_laundering
