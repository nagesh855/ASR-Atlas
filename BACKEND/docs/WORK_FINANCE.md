# Phase 5 Work and Financial Management

## Work Management

Each work has:

- UUID work ID
- unique work code
- name
- department
- mandal
- optional Gram Panchayat
- optional habitation
- work type
- optional grant
- assigned officer
- responsible officers
- sanction amount
- start date
- expected completion date
- extensions
- physical progress records
- handover status
- bottlenecks
- action owners and deadlines

Responsible officers are stored in `work_responsible_officers`. Work extensions are
stored in `work_extensions`. Bottlenecks are stored in `work_bottlenecks`. Action
owners/deadlines are stored in `work_actions`.

## Physical versus Financial Progress

`work_progress` stores physical progress percentages and 100% completion separately.
It does not update handover status.

`handover_status` is separate and must be changed explicitly.

Financial progress is calculated from certified payments divided by sanction amount.
It is not inferred from physical progress.

## Financial Records

`sanctions` stores sanction records.

`agreements` stores agreement number, contractor, date, and amount.

`bills` stores bill amount, status, net passed amount, certified bill status, and
certification timestamp.

`certified_payments` stores immutable payment transaction rows. Payment reference is
unique. Payment rows are not updated or deleted through the API.

`uncertified_claims` stores claims separately from certified bills and payments.

## Pending Certified Payment

For each certified bill:

```text
pending = net_passed_amount - sum(certified_payments for that bill)
```

The API rejects a payment when it exceeds the bill's pending amount.

The financial summary sums pending per bill. It does not mix uncertified claims.

## Expenditure

Expenditure is the sum of certified payment transactions. Bill amount and uncertified
claim amount are not expenditure.

## Authorization

Work APIs require:

- `works.create`
- `works.read`
- `works.update`

Finance APIs require:

- `finance.read`
- `finance.update`

Contractor/officer APIs require their corresponding permission.

Super Admin is system-wide.

Other users are filtered by assigned district/mandal/Gram Panchayat/habitation.

Field Engineer access is limited to work assigned to their officer record or listed
as a responsible officer.

## Decimal Rules

Monetary fields use PostgreSQL `NUMERIC(18,2)` and Pydantic `Decimal`.

No floating-point monetary calculation is used.
