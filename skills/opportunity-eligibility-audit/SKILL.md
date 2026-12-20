---
name: opportunity-eligibility-audit
description: "Verify live startup credit, grant, and accelerator eligibility strictly against official program pages."
---

# Opportunity Eligibility Audit

## Workflow
1. Fetch the official program URL (never trust third-party blog summaries for caps or deadlines).
2. Extract verbatim: program name, legal entity requirement, incorporation/age window, funding cap, equity/non-dilutive status, expiration rules, and official deadline.
3. Mark missing fields `UNKNOWN` (never estimate or carry forward prior-year terms).
4. Append a dated SCD Type 2 row to the opportunities ledger with exact source URL and `verified_date`.
