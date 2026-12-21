"""Cited-submission checklist verifier and hash-chained SCD Type 2 receipt ledger."""

from __future__ import annotations

import copy
import hashlib
import json
from typing import Any, Dict, Iterable, List, Mapping, Optional

from .grid_runtime import get_axis, load_grid
from .planner import _is_valid_url, assert_no_embedded_secrets


def verify_cited_submission(
    submission_payload: Mapping[str, Any],
    *,
    grid: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Verify draft answers against character caps, epistemic tags, and mandatory HTTPS citations."""
    cfg = grid or load_grid()
    assert_no_embedded_secrets(submission_payload, get_axis(cfg, "secret_firewall_prefixes"))

    allowed_tags = {str(t).lower() for t in get_axis(cfg, "allowed_epistemic_tags")}
    req_scheme = str(get_axis(cfg, "required_citation_scheme"))

    answers = submission_payload.get("answers", [])
    if not isinstance(answers, list) or not answers:
        raise ValueError("Submission payload must contain a non-empty 'answers' list")

    findings: List[Dict[str, str]] = []
    open_items: List[str] = list(submission_payload.get("open_items_for_reviewer", []))
    verified_answers: List[Dict[str, Any]] = []

    for idx, raw in enumerate(answers):
        if not isinstance(raw, Mapping):
            raise ValueError(f"Answer #{idx + 1} must be a JSON object")
        qid = str(raw.get("question_id") or f"q_{idx + 1}").strip()
        answer_text = str(raw.get("answer_text") or "").strip()
        max_chars = raw.get("max_chars")
        tag = str(raw.get("epistemic_tag") or "").strip().lower()
        citations = [str(u).strip() for u in (raw.get("citation_urls") or []) if str(u).strip()]

        if not answer_text:
            findings.append({"question_id": qid, "issue": "empty_answer_text"})
        if max_chars is not None and not isinstance(max_chars, bool):
            cap = int(max_chars)
            if len(answer_text) > cap:
                findings.append({"question_id": qid, "issue": f"exceeds_max_chars:{len(answer_text)}>{cap}"})

        if tag not in allowed_tags:
            findings.append({"question_id": qid, "issue": f"invalid_epistemic_tag:{tag or 'missing'}"})
        elif tag == "unknown":
            open_items.append(f"Resolve UNKNOWN evidence gap for {qid}")
        elif tag == "measured":
            if not citations or not all(_is_valid_url(u, req_scheme) for u in citations):
                findings.append({"question_id": qid, "issue": "measured_claim_missing_valid_https_citation"})

        if tag == "modeled" and "modeled" not in answer_text.lower():
            findings.append({"question_id": qid, "issue": "modeled_claim_must_state_modeled_in_text"})

        verified_answers.append(
            {
                "question_id": qid,
                "char_length": len(answer_text),
                "max_chars": max_chars,
                "epistemic_tag": tag,
                "citation_count": len(citations),
            }
        )

    passed = len(findings) == 0
    return {
        "schema_id": "universal.cited_submission_verification.v1",
        "draft_only": True,
        "human_review_required": True,
        "passed": passed,
        "finding_count": len(findings),
        "findings": findings,
        "open_items_for_reviewer": sorted(set(str(x) for x in open_items if str(x).strip())),
        "answers_checked": verified_answers,
    }


def _compute_row_digest(row_without_hash: Mapping[str, Any]) -> str:
    canonical = json.dumps(row_without_hash, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def append_scd2_ledger_event(
    existing_rows: Iterable[Mapping[str, Any]],
    event: Mapping[str, Any],
    *,
    grid: Optional[Mapping[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Append an immutable SCD Type 2 status transition sealed with a SHA-256 chain."""
    cfg = grid or load_grid()
    assert_no_embedded_secrets(event, get_axis(cfg, "secret_firewall_prefixes"))

    gen_char = str(get_axis(cfg, "genesis_hash_char"))
    gen_len = int(get_axis(cfg, "genesis_hash_length"))
    genesis_hash = gen_char * gen_len

    opp_id = str(event.get("opportunity_id") or "").strip()
    status = str(event.get("status") or "").strip()
    ts = str(event.get("event_timestamp") or "").strip()
    if not opp_id or not status or not ts:
        raise ValueError("Ledger event requires opportunity_id, status, and event_timestamp")

    updated_rows: List[Dict[str, Any]] = []
    prev_hash = genesis_hash

    for raw in existing_rows:
        row = copy.deepcopy(dict(raw))
        if str(row.get("opportunity_id")) == opp_id and bool(row.get("is_current", False)):
            row["is_current"] = False
            row["valid_to"] = ts
            row.pop("row_sha256", None)
            row["prev_row_sha256"] = prev_hash
            row["row_sha256"] = _compute_row_digest(row)
        else:
            row_no_hash = {k: v for k, v in row.items() if k != "row_sha256"}
            row_no_hash["prev_row_sha256"] = prev_hash
            row = {**row_no_hash, "row_sha256": _compute_row_digest(row_no_hash)}
        prev_hash = str(row["row_sha256"])
        updated_rows.append(row)

    new_row_core: Dict[str, Any] = {
        "seq": len(updated_rows) + 1,
        "opportunity_id": opp_id,
        "status": status,
        "valid_from": ts,
        "valid_to": None,
        "is_current": True,
        "receipt_ref": str(event.get("receipt_ref") or "NONE").strip(),
        "prev_row_sha256": prev_hash,
    }
    new_row_core["row_sha256"] = _compute_row_digest(new_row_core)
    updated_rows.append(new_row_core)
    return updated_rows
