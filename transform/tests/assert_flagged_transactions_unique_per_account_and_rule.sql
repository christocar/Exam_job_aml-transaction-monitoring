{#
    Each transaction may appear only once per flagged account and rule in
    flagged_transactions. Returns the duplicated combinations; zero rows
    means the test passes.
#}

select
    account_key,
    rule_name,
    transaction_id,
    count(*) as row_count
from {{ ref('flagged_transactions') }}
group by account_key, rule_name, transaction_id
having count(*) > 1