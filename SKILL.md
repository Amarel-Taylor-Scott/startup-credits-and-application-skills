---
name: startup-credits-and-application-skills
description: Routing index for four agent playbooks covering startup credit/grant eligibility verification, cited application drafting, free-tier tracking, and SCD Type 2 deadline ledgers.
---

# startup-credits-and-application-skills

Route startup credit, cloud-tier, and non-dilutive grant workflows to the four focused playbooks stored under `skills/`.

## Guardrails
- Never fabricate metrics, traction, deadlines, credit caps, revenue, or bios; mark missing terms `UNKNOWN`.
- Never automate ToS/CAPTCHA bypasses or unsolicited outreach, and never store API keys, tokens, or payment numbers in trackers.
- Require human review before submitting any legal, financial, grant, or accelerator application.

## Nested Skill Index
1. Eligibility auditing from official program pages: [`skills/opportunity-eligibility-audit/SKILL.md`](skills/opportunity-eligibility-audit/SKILL.md)
2. Evidence-backed drafting with citation URLs and `modeled` vs `measured` labels: [`skills/cited-application-drafter/SKILL.md`](skills/cited-application-drafter/SKILL.md)
3. Cloud, AI API, hosting, and open-source free-tier cap tracking: [`skills/free-tier-and-credit-tracker/SKILL.md`](skills/free-tier-and-credit-tracker/SKILL.md)
4. Lock-free SCD Type 2 application queue and receipt logging: [`skills/deadline-and-receipt-ledger/SKILL.md`](skills/deadline-and-receipt-ledger/SKILL.md)

## Workflow
1. Run `opportunity-eligibility-audit` first on the official program page to record verified terms.
2. Track existing credit pools and expiration alerts with `free-tier-and-credit-tracker`.
3. Draft answers strictly from verified receipts using `cited-application-drafter` and route open items to human review.
4. Track status changes and confirmation receipts inside `deadline-and-receipt-ledger`.
