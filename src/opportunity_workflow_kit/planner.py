"""Deterministic EV/hour opportunity evaluator and allocation expiration burn planner."""

from __future__ import annotations

import datetime as dt
import urllib.parse
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Iterable, List, Mapping, Optional

from .grid_runtime import get_axis, load_grid


def _parse_iso_date(raw: Any) -> Optional[dt.date]:
    text = str(raw or "").strip()
    if not text or text.upper() == "UNKNOWN":
        return None
    return dt.date.fromisoformat(text)


def _is_valid_url(url_text: str, required_scheme: str) -> bool:
    clean = str(url_text or "").strip()
    if not clean or any(ch.isspace() for ch in clean):
        return False
    parsed = urllib.parse.urlsplit(clean)
    return parsed.scheme == required_scheme and bool(parsed.netloc)


def _quantize_str(val: Decimal, places: int) -> str:
    if places <= 0:
        quantum = Decimal(1)
    else:
        quantum = Decimal("0." + ("0" * (places - 1)) + "1")
    return str(val.quantize(quantum, rounding=ROUND_HALF_UP))


def assert_no_embedded_secrets(payload: Any, prefixes: Iterable[str]) -> None:
    """Fail closed if any string value in payload contains secret token prefixes."""
    token_list = [str(p) for p in prefixes if str(p)]

    def _walk(obj: Any) -> None:
        if isinstance(obj, str):
            for pref in token_list:
                if pref in obj:
                    raise ValueError(f"Secret firewall blocked token prefix: {pref.strip()}")
        elif isinstance(obj, Mapping):
            for k, v in obj.items():
                _walk(str(k))
                _walk(v)
        elif isinstance(obj, (list, tuple)):
            for item in obj:
                _walk(item)

    _walk(payload)


def evaluate_opportunities(
    opportunities: Iterable[Mapping[str, Any]],
    *,
    as_of_date: str,
    grid: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Rank verified opportunities by analog fit-weighted EV/hour while preserving UNKNOWN fields honestly."""
    cfg = grid or load_grid()
    assert_no_embedded_secrets(list(opportunities) if not isinstance(opportunities, list) else opportunities, get_axis(cfg, "secret_firewall_prefixes"))
    ref_date = dt.date.fromisoformat(str(as_of_date).strip())
    scale_max = Decimal(str(get_axis(cfg, "analog_scale_max")))
    places = int(get_axis(cfg, "decimal_round_places"))
    req_scheme = str(get_axis(cfg, "required_citation_scheme"))

    evaluated: List[Dict[str, Any]] = []
    for idx, raw in enumerate(opportunities):
        opp_id = str(raw.get("opportunity_id") or f"opp_{idx + 1}").strip()
        name = str(raw.get("name") or "UNKNOWN").strip()
        source_url = str(raw.get("source_url") or "").strip()
        verified_date = str(raw.get("verified_date") or "UNKNOWN").strip()
        url_ok = _is_valid_url(source_url, req_scheme)

        deadline_raw = raw.get("deadline_date", "UNKNOWN")
        deadline_dt = _parse_iso_date(deadline_raw)
        days_until_deadline: Optional[int] = None
        is_expired = False
        if deadline_dt is not None:
            days_until_deadline = (deadline_dt - ref_date).days
            is_expired = days_until_deadline < 0

        raw_cap = raw.get("max_value_amount")
        raw_hours = raw.get("estimated_effort_hours")
        raw_fit = raw.get("analog_fit_confidence", 0)

        fit_dec = Decimal(str(raw_fit))
        if fit_dec < Decimal(0) or fit_dec > scale_max:
            raise ValueError(f"analog_fit_confidence must lie in [0, {scale_max}] for {opp_id}")

        ev_per_hour_dec: Optional[Decimal] = None
        expected_value_dec: Optional[Decimal] = None
        if (
            raw_cap is not None
            and str(raw_cap).upper() != "UNKNOWN"
            and raw_hours is not None
            and str(raw_hours).upper() != "UNKNOWN"
        ):
            cap_dec = Decimal(str(raw_cap))
            hrs_dec = Decimal(str(raw_hours))
            if hrs_dec <= Decimal(0):
                raise ValueError(f"estimated_effort_hours must be positive for {opp_id}")
            if cap_dec < Decimal(0):
                raise ValueError(f"max_value_amount must be non-negative for {opp_id}")
            expected_value_dec = cap_dec * (fit_dec / scale_max)
            ev_per_hour_dec = expected_value_dec / hrs_dec

        eligible_flag = (not is_expired) and url_ok and (verified_date.upper() != "UNKNOWN")
        evaluated.append(
            {
                "opportunity_id": opp_id,
                "name": name,
                "source_url": source_url,
                "official_url_valid": url_ok,
                "verified_date": verified_date,
                "deadline_date": "UNKNOWN" if deadline_dt is None else deadline_dt.isoformat(),
                "days_until_deadline": days_until_deadline,
                "is_expired": is_expired,
                "non_dilutive": raw.get("non_dilutive", "UNKNOWN"),
                "max_value_amount": "UNKNOWN" if expected_value_dec is None else str(raw_cap),
                "analog_fit_confidence": float(fit_dec),
                "expected_value_modeled": "UNKNOWN" if expected_value_dec is None else _quantize_str(expected_value_dec, places),
                "ev_per_hour_modeled": "UNKNOWN" if ev_per_hour_dec is None else _quantize_str(ev_per_hour_dec, places),
                "ready_for_drafting": eligible_flag,
                "human_review_required": True,
                "_sort_ev": Decimal(-1) if (ev_per_hour_dec is None or is_expired) else ev_per_hour_dec,
            }
        )

    evaluated.sort(key=lambda item: (-item["_sort_ev"], str(item["opportunity_id"])))
    for row in evaluated:
        del row["_sort_ev"]

    return {
        "schema_id": "universal.opportunity_ranking_report.v1",
        "as_of_date": ref_date.isoformat(),
        "epistemic_note": "expected_value_modeled and ev_per_hour_modeled are modeled prioritization scores, never guaranteed awards.",
        "human_review_required": True,
        "total_opportunities": len(evaluated),
        "opportunities": evaluated,
    }


def plan_allocation_burn(
    pools: Iterable[Mapping[str, Any]],
    *,
    as_of_date: str,
    grid: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Audit active credit/free-tier pools for expiration horizons, stranded value, and billing-alert hygiene."""
    cfg = grid or load_grid()
    pool_list = list(pools)
    assert_no_embedded_secrets(pool_list, get_axis(cfg, "secret_firewall_prefixes"))

    ref_date = dt.date.fromisoformat(str(as_of_date).strip())
    horizons = sorted([int(d) for d in get_axis(cfg, "expiration_alert_horizons_days")])
    places = int(get_axis(cfg, "decimal_round_places"))

    pool_reports: List[Dict[str, Any]] = []
    alerts_count = 0

    for idx, raw in enumerate(pool_list):
        pool_id = str(raw.get("pool_id") or f"pool_{idx + 1}").strip()
        provider = str(raw.get("provider") or "unspecified").strip()
        remaining = Decimal(str(raw.get("remaining_balance", 0)))
        daily_burn = Decimal(str(raw.get("daily_burn_rate", 0)))
        billing_alert_ok = bool(raw.get("billing_alert_configured", False))
        exp_dt = _parse_iso_date(raw.get("expiration_date"))

        days_left: Optional[int] = None
        active_horizon_alert: Optional[str] = None
        stranded_balance = Decimal(0)
        if exp_dt is not None:
            days_left = (exp_dt - ref_date).days
            if days_left < 0:
                active_horizon_alert = "expired"
            else:
                for h_days in horizons:
                    if days_left <= h_days:
                        active_horizon_alert = f"expiring_within_{h_days}_days"
                        break
                projected_spend = daily_burn * Decimal(max(0, days_left))
                if remaining > projected_spend:
                    stranded_balance = remaining - projected_spend

        runway_days: Optional[str] = None
        if daily_burn > Decimal(0):
            runway_days = _quantize_str(remaining / daily_burn, places)

        flags: List[str] = []
        if not billing_alert_ok:
            flags.append("missing_billing_alert_guardrail")
        if active_horizon_alert is not None:
            flags.append(active_horizon_alert)
        if stranded_balance > Decimal(0):
            flags.append("stranded_balance_at_expiration_risk")
        if flags:
            alerts_count += 1

        pool_reports.append(
            {
                "pool_id": pool_id,
                "provider": provider,
                "remaining_balance": _quantize_str(remaining, places),
                "daily_burn_rate": _quantize_str(daily_burn, places),
                "projected_runway_days": runway_days,
                "expiration_date": "NONE" if exp_dt is None else exp_dt.isoformat(),
                "days_until_expiration": days_left,
                "projected_stranded_balance": _quantize_str(stranded_balance, places),
                "billing_alert_configured": billing_alert_ok,
                "action_flags": flags,
            }
        )

    return {
        "schema_id": "universal.allocation_burn_report.v1",
        "as_of_date": ref_date.isoformat(),
        "total_pools": len(pool_reports),
        "pools_with_alerts": alerts_count,
        "pools": pool_reports,
    }
