---
name: startup-credits-and-application-skills
description: Routing index and pure-stdlib opportunity-workflow-kit CLI covering non-dilutive eligibility EV/hour ranking, credit burn-runway alerts, cited application verification, and hash-chained SCD Type 2 receipt ledgers.
---

# startup-credits-and-application-skills

Route startup credit, cloud-tier, and non-dilutive grant workflows to the four focused playbooks stored under `skills/` and verify every step deterministically with `opportunity-workflow-kit` (`config/workflow_grid.json`).

## Guardrails
- Never fabricate metrics, traction, deadlines, credit caps, revenue, or bios; mark missing terms `UNKNOWN`.
- Never automate ToS/CAPTCHA bypasses or unsolicited outreach, and never store API keys, tokens, or payment numbers in trackers (enforced by `assert_no_embedded_secrets`).
- Require human review before submitting any legal, financial, grant, or accelerator application.

## Nested Skill Index
1. Eligibility auditing from official program pages: [`skills/opportunity-eligibility-audit/SKILL.md`](skills/opportunity-eligibility-audit/SKILL.md)
2. Evidence-backed drafting with citation URLs and `modeled` vs `measured` labels: [`skills/cited-application-drafter/SKILL.md`](skills/cited-application-drafter/SKILL.md)
3. Cloud, AI API, hosting, and open-source free-tier cap tracking: [`skills/free-tier-and-credit-tracker/SKILL.md`](skills/free-tier-and-credit-tracker/SKILL.md)
4. Lock-free SCD Type 2 application queue and receipt logging: [`skills/deadline-and-receipt-ledger/SKILL.md`](skills/deadline-and-receipt-ledger/SKILL.md)

## Workflow
1. Run `opportunity-eligibility-audit` on official program pages and rank verified terms by `0-100` analog fit-weighted EV/hour via `opportunity-workflow-kit rank-opportunities --input opps.json --as-of YYYY-MM-DD`.
2. Audit credit pools, `60/30/14`-day expiration alerts, and stranded balances with `opportunity-workflow-kit plan-burn --input pools.json --as-of YYYY-MM-DD`.
3. Verify draft character caps, `measured` HTTPS citations, and `modeled` disclosures via `opportunity-workflow-kit verify-draft --input draft.json`.
4. Append immutable SHA-256-chained SCD Type 2 status transitions via `opportunity-workflow-kit append-ledger --ledger ledger.json --event event.json`.
