---
name: deadline-and-receipt-ledger
description: "Maintain a lock-free SCD Type 2 application queue with confirmation receipts and follow-up dates."
---

# Deadline & Receipt Ledger

## Schema Columns
`task_id, program_name, category, official_url, deadline_utc, eligibility_status, draft_link, submission_status, confirmation_receipt, verified_date, effective_from, effective_to, is_current`

## Workflow
1. Close prior row (`is_current=false`, set `effective_to`) and append a new row whenever status changes.
2. Record confirmation email/ID summary (zero secrets) after human submission.
3. Queue computer-use inbox verification checks cleanly without exposing credentials.
