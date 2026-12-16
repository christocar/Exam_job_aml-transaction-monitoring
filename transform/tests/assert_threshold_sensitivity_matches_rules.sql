{#
    The rows of rule_threshold_sensitivity at today's thresholds must give
    the same result as the detection rules in rule_evaluation. Returns the
    rules where they differ; zero rows means the test passes.
#}

select
    e.rule_name,
    e.flagged_accounts              as rule_flagged_accounts,
    s.flagged_accounts              as sensitivity_flagged_accounts,
    e.flagged_laundering_accounts   as rule_laundering_accounts,
    s.flagged_laundering_accounts   as sensitivity_laundering_accounts
from {{ ref('rule_evaluation') }} as e
left join {{ ref('rule_threshold_sensitivity') }} as s
    on  s.rule_name = e.rule_name
    and s.is_current
where s.rule_name is null
   or s.flagged_accounts != e.flagged_accounts
   or s.flagged_laundering_accounts != e.flagged_laundering_accounts
   