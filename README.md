# Startup Credits, Grants & Application Skills (MIT)

Reusable, agent-readable `SKILL.md` playbooks plus a pure-stdlib, grid-governed Python verification CLI (`opportunity-workflow-kit`) for evaluating non-dilutive opportunities by `0-100` analog fit-weighted EV/hour, auditing credit-pool expiration burn runways, verifying cited draft answers, and maintaining hash-chained SCD Type 2 receipt ledgers.

- Zero fabricated metrics, zero automated ToS/CAPTCHA bypass, zero unsolicited outreach, fail-closed secret firewall.
- Human final review required before submitting any legal, financial, grant, or accelerator application.

## Skills Included
1. [`skills/opportunity-eligibility-audit/SKILL.md`](skills/opportunity-eligibility-audit/SKILL.md)
2. [`skills/cited-application-drafter/SKILL.md`](skills/cited-application-drafter/SKILL.md)
3. [`skills/free-tier-and-credit-tracker/SKILL.md`](skills/free-tier-and-credit-tracker/SKILL.md)
4. [`skills/deadline-and-receipt-ledger/SKILL.md`](skills/deadline-and-receipt-ledger/SKILL.md)

## Deterministic CLI (`opportunity-workflow-kit`)

```bash
pip install --no-deps --no-build-isolation -e .
opportunity-workflow-kit rank-opportunities --input opportunities.json --as-of 2026-12-21
opportunity-workflow-kit plan-burn --input credit_pools.json --as-of 2026-12-21
opportunity-workflow-kit verify-draft --input draft_answers.json
opportunity-workflow-kit append-ledger --ledger scd2_ledger.json --event status_event.json
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Companion directory: [ai-startup-funding-and-credits-directory](https://github.com/Amarel-Taylor-Scott/ai-startup-funding-and-credits-directory)
| Teleion Labs: [teleionlabs.com](https://teleionlabs.com/) | Benchmarks: [benchmarks.teleionlabs.com/portfolio/](https://benchmarks.teleionlabs.com/portfolio/)
