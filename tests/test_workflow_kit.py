"""Unit and AST/naming conformance tests for opportunity_workflow_kit."""

from __future__ import annotations

import ast
import json
import tempfile
import unittest
from pathlib import Path

from opportunity_workflow_kit import (
    append_scd2_ledger_event,
    evaluate_opportunities,
    get_axis,
    load_grid,
    plan_allocation_burn,
    verify_cited_submission,
)
from opportunity_workflow_kit.cli import main as cli_main

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PACKAGE_ROOT / "src" / "opportunity_workflow_kit"
ALLOWED_NUMBERS = {0, 1, -1, 0.0, 1.0}


class OpportunityWorkflowKitTests(unittest.TestCase):
    def test_opportunity_ranker_ev_per_hour_and_unknown_honesty(self) -> None:
        opps = [
            {
                "opportunity_id": "grant_a",
                "name": "Federal R&D Grant",
                "source_url": "https://www.grants.gov/search-results-detail/1001",
                "verified_date": "2026-12-20",
                "deadline_date": "2027-01-15",
                "non_dilutive": True,
                "max_value_amount": "50000",
                "estimated_effort_hours": "25",
                "analog_fit_confidence": 80,
            },
            {
                "opportunity_id": "credits_b",
                "name": "Cloud Tier Program",
                "source_url": "https://developers.cloudflare.com/workers/",
                "verified_date": "2026-12-20",
                "deadline_date": "UNKNOWN",
                "non_dilutive": True,
                "max_value_amount": "UNKNOWN",
                "estimated_effort_hours": "2",
                "analog_fit_confidence": 90,
            },
        ]
        res = evaluate_opportunities(opps, as_of_date="2026-12-21")
        self.assertEqual(res["total_opportunities"], 2)
        first = res["opportunities"][0]
        self.assertEqual(first["opportunity_id"], "grant_a")
        self.assertEqual(first["expected_value_modeled"], "40000.00")
        self.assertEqual(first["ev_per_hour_modeled"], "1600.00")
        self.assertEqual(first["days_until_deadline"], 25)
        second = res["opportunities"][1]
        self.assertEqual(second["ev_per_hour_modeled"], "UNKNOWN")
        self.assertEqual(second["deadline_date"], "UNKNOWN")

    def test_allocation_burn_planner_and_secret_firewall(self) -> None:
        pools = [
            {
                "pool_id": "edge_compute_pool",
                "provider": "edge_cloud",
                "remaining_balance": "9200",
                "daily_burn_rate": "50",
                "expiration_date": "2027-01-10",
                "billing_alert_configured": False,
            }
        ]
        rep = plan_allocation_burn(pools, as_of_date="2026-12-21")
        self.assertEqual(rep["pools_with_alerts"], 1)
        flags = rep["pools"][0]["action_flags"]
        self.assertIn("missing_billing_alert_guardrail", flags)
        self.assertIn("expiring_within_30_days", flags)
        self.assertIn("stranded_balance_at_expiration_risk", flags)

        with self.assertRaises(ValueError):
            plan_allocation_burn([{"pool_id": "leak", "notes": "ghp_1234567890secret"}], as_of_date="2026-12-21")

    def test_cited_submission_verifier_and_scd2_ledger_cli(self) -> None:
        bad_draft = {
            "answers": [
                {
                    "question_id": "q1",
                    "answer_text": "We have 10,000 active deployments.",
                    "max_chars": 200,
                    "epistemic_tag": "measured",
                    "citation_urls": [],
                }
            ]
        }
        bad_res = verify_cited_submission(bad_draft)
        self.assertFalse(bad_res["passed"])

        good_draft = {
            "answers": [
                {
                    "question_id": "q1",
                    "answer_text": "Published 34 deterministic packages under MIT.",
                    "max_chars": 200,
                    "epistemic_tag": "measured",
                    "citation_urls": ["https://github.com/Amarel-Taylor-Scott"],
                },
                {
                    "question_id": "q2",
                    "answer_text": "Modeled 12-month conversion trajectory under conservative assumptions.",
                    "max_chars": 200,
                    "epistemic_tag": "modeled",
                    "citation_urls": [],
                },
            ]
        }
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            draft_p = tmp / "draft.json"
            draft_p.write_text(json.dumps(good_draft), encoding="utf-8")
            self.assertEqual(cli_main(["verify-draft", "--input", str(draft_p)]), 0)

            ledger_p = tmp / "ledger.json"
            ev1_p = tmp / "ev1.json"
            ev2_p = tmp / "ev2.json"
            ev1_p.write_text(
                json.dumps({"opportunity_id": "opp_1", "status": "drafted", "event_timestamp": "2026-12-20T10:00:00Z"}),
                encoding="utf-8",
            )
            ev2_p.write_text(
                json.dumps(
                    {
                        "opportunity_id": "opp_1",
                        "status": "submitted_after_human_review",
                        "event_timestamp": "2026-12-21T02:00:00Z",
                        "receipt_ref": "RCPT-2026-01",
                    }
                ),
                encoding="utf-8",
            )
            self.assertEqual(cli_main(["append-ledger", "--ledger", str(ledger_p), "--event", str(ev1_p)]), 0)
            self.assertEqual(cli_main(["append-ledger", "--ledger", str(ledger_p), "--event", str(ev2_p)]), 0)
            rows = json.loads(ledger_p.read_text(encoding="utf-8"))
            self.assertEqual(len(rows), 2)
            self.assertFalse(rows[0]["is_current"])
            self.assertEqual(rows[0]["valid_to"], "2026-12-21T02:00:00Z")
            self.assertTrue(rows[1]["is_current"])
            self.assertEqual(rows[1]["prev_row_sha256"], rows[0]["row_sha256"])

    def test_ast_zero_magic_literals_domain_agnostic_and_skill_frontmatter(self) -> None:
        grid = load_grid()
        forbidden = [str(x).lower() for x in get_axis(grid, "forbidden_domain_tokens")]
        for py_file in sorted(SRC_DIR.glob("*.py")):
            text = py_file.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text)
            low_name = py_file.name.lower()
            for tok in forbidden:
                self.assertNotIn(tok, low_name)
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
                    for tok in forbidden:
                        self.assertNotIn(tok, node.name.lower())
                if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                    self.assertIn(node.value, ALLOWED_NUMBERS, f"{py_file.name}:{node.lineno}:{node.value}")

        skills = sorted((PACKAGE_ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual(len(skills), 4)
        for sk in skills:
            txt = sk.read_text(encoding="utf-8")
            self.assertTrue(txt.startswith("---\n"))
            self.assertNotIn("\u2014", txt)


if __name__ == "__main__":
    unittest.main()
