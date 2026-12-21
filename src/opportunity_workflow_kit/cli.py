"""CLI for opportunity EV/hour ranking, allocation burn planning, cited-draft verification, and SCD2 ledgers."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Optional, Sequence

from .grid_runtime import get_axis, load_grid
from .planner import evaluate_opportunities, plan_allocation_burn
from .submission_gate import append_scd2_ledger_event, verify_cited_submission


def _write_json(payload: Any, indent: int, output_path: Optional[str]) -> None:
    rendered = json.dumps(payload, indent=indent, sort_keys=True) + "\n"
    if output_path:
        Path(output_path).write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="opportunity-workflow-kit",
        description="Grid-governed non-dilutive opportunity ranker, credit burn planner, and cited-submission verifier.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    rank_p = sub.add_parser("rank-opportunities", help="Rank verified opportunities by analog fit-weighted EV/hour.")
    rank_p.add_argument("--input", required=True, help="JSON file containing opportunity list.")
    rank_p.add_argument("--as-of", dest="as_of", required=True, help="Reference ISO date (YYYY-MM-DD).")
    rank_p.add_argument("--output", default=None, help="Optional output JSON path.")
    rank_p.add_argument("--grid", default=None, help="Optional workflow_grid.json override.")

    burn_p = sub.add_parser("plan-burn", help="Audit active credit pools for expiration horizons and stranded value.")
    burn_p.add_argument("--input", required=True, help="JSON file containing allocation pools.")
    burn_p.add_argument("--as-of", dest="as_of", required=True, help="Reference ISO date (YYYY-MM-DD).")
    burn_p.add_argument("--output", default=None, help="Optional output JSON path.")
    burn_p.add_argument("--grid", default=None, help="Optional workflow_grid.json override.")

    verify_p = sub.add_parser("verify-draft", help="Verify cited draft answers against char limits and HTTPS citations.")
    verify_p.add_argument("--input", required=True, help="JSON file containing draft answers.")
    verify_p.add_argument("--output", default=None, help="Optional output JSON path.")
    verify_p.add_argument("--grid", default=None, help="Optional workflow_grid.json override.")

    ledger_p = sub.add_parser("append-ledger", help="Append an immutable SCD Type 2 receipt transition.")
    ledger_p.add_argument("--ledger", required=True, help="Existing ledger JSON list path (created if missing).")
    ledger_p.add_argument("--event", required=True, help="Event JSON object path.")
    ledger_p.add_argument("--output", default=None, help="Optional output ledger JSON path.")
    ledger_p.add_argument("--grid", default=None, help="Optional workflow_grid.json override.")

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    grid = load_grid(args.grid)
    indent = int(get_axis(grid, "json_indent_spaces"))

    if args.command == "rank-opportunities":
        raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
        items = raw["opportunities"] if isinstance(raw, dict) and "opportunities" in raw else raw
        report = evaluate_opportunities(items, as_of_date=args.as_of, grid=grid)
        _write_json(report, indent, args.output)
        return 0

    if args.command == "plan-burn":
        raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
        pools = raw["pools"] if isinstance(raw, dict) and "pools" in raw else raw
        report = plan_allocation_burn(pools, as_of_date=args.as_of, grid=grid)
        _write_json(report, indent, args.output)
        return 0

    if args.command == "verify-draft":
        raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
        report = verify_cited_submission(raw, grid=grid)
        _write_json(report, indent, args.output)
        return 0 if bool(report["passed"]) else 1

    if args.command == "append-ledger":
        ledger_path = Path(args.ledger)
        existing = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.is_file() else []
        ev = json.loads(Path(args.event).read_text(encoding="utf-8"))
        updated = append_scd2_ledger_event(existing, ev, grid=grid)
        _write_json(updated, indent, args.output or str(ledger_path))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
