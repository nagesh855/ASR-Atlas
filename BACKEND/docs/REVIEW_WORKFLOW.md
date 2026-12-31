# Phase 8 Review and Approval Workflow

## Workflow

```text
Inspection Submitted
  -> Pending Review
  -> Accepted
or
  -> Returned
  -> Resubmission
  -> Pending Review
  -> Re-review
```

## Reviewers

Authorized reviewers are:

- Assistant Engineer
- Assistant Executive Engineer
- Super Admin for system administration

Reviewers require:

- `reviews.decide` permission
- jurisdiction access to the inspection work
- AE/AEE role for official decisions

## Acceptance

Acceptance creates an immutable `ReviewDecision`:

- decision: accepted
- reviewer_user_id
- created_at timestamp
- reviewer comments
- inspection_id

Inspection review status changes to `accepted`.

The inspector receives an `inspection_accepted` notification.

## Return

Return requires:

- non-empty return reason
- future correction deadline
- optional reviewer comments

Inspection review status changes to `returned`.

The inspector receives an `inspection_returned` notification with reason and deadline.

## Resubmission

A returned inspection can be resubmitted using Phase 6 inspection submission with:

```text
resubmission_of_inspection_id
```

The new inspection:

- receives a new client UUID
- links to the returned parent
- starts in pending_review
- increments the parent resubmission_count

## Previous and AI View

`GET /api/v1/reviews/{inspection_id}` includes:

- current inspection
- previous inspection
- latest AI comparison summary
- complete review decision history

AI suggestions are advisory. AI output never automatically accepts an inspection.

## Immutable History

Review decisions:

- are append-only
- have reviewer identity
- have created_at timestamp
- cannot be updated or deleted through review APIs
- preserve accepted/returned history

Existing AI human-review decisions are backfilled with inspection_id.

## Notifications

Accept/return actions generate notifications for the inspector.

`GET /api/v1/notifications` lists notifications.

`POST /api/v1/notifications/read` marks selected notification IDs read.
