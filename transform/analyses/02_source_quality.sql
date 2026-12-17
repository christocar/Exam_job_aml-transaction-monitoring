-- 02_source_quality
-- Format problems in the raw files that the staging layer has to handle.
-- Each row is one check: how many rows match it, out of how many.
-- Led to decision 010 (normalized bank IDs and a composite account key).
-- Run: see docs/data_profiling.md

with raw_transactions as (

    select * from {{ source('aml_raw', 'transactions') }}

),

raw_accounts as (

    select * from {{ source('aml_raw', 'accounts') }}

),

account_numbers_at_several_banks as (

    select account_number
    from raw_accounts
    group by account_number
    having count(distinct bank_id) > 1

),

-- Join transactions to accounts with the bank ID exactly as written...
joined_as_written as (

    select count(*) as matched
    from raw_transactions as t
    inner join raw_accounts as a
        on t.from_bank = a.bank_id
       and t.from_account = a.account_number

),

-- ...and with the leading zeros removed, as the staging layer does
joined_normalized as (

    select count(*) as matched
    from raw_transactions as t
    inner join raw_accounts as a
        on safe_cast(t.from_bank as int64) = safe_cast(a.bank_id as int64)
       and t.from_account = a.account_number

),

transaction_count as (

    select count(*) as total from raw_transactions

),

account_count as (

    select count(*) as total from raw_accounts

)

select 'transactions: bank ID with leading zero' as check_name,
       countif(starts_with(from_bank, '0')) as matching_rows, count(*) as total_rows
from raw_transactions
union all
select 'accounts: bank ID with leading zero',
       countif(starts_with(bank_id, '0')), count(*)
from raw_accounts
union all
select 'transactions: timestamp not in format YYYY/MM/DD HH:MM',
       countif(safe.parse_datetime('%Y/%m/%d %H:%M', `timestamp`) is null), count(*)
from raw_transactions
union all
select 'transactions: amount not numeric',
       countif(safe_cast(amount_paid as numeric) is null
               or safe_cast(amount_received as numeric) is null), count(*)
from raw_transactions
union all
select 'accounts: account number used at more than one bank',
       (select count(*) from account_numbers_at_several_banks), total
from account_count
union all
select 'transactions joined to an account, bank ID as written',
       j.matched, c.total
from joined_as_written as j
cross join transaction_count as c
union all
select 'transactions joined to an account, leading zeros removed',
       j.matched, c.total
from joined_normalized as j
cross join transaction_count as c
