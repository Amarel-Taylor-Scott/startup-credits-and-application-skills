"""Pure-stdlib grid-governed opportunity ranker, allocation burn planner, and cited-submission gate."""

from .grid_runtime import get_axis, load_grid, resolve_default_grid_path
from .planner import assert_no_embedded_secrets, evaluate_opportunities, plan_allocation_burn
from .submission_gate import append_scd2_ledger_event, verify_cited_submission

__version__ = "0.2.0"

__all__ = [
    "__version__",
    "append_scd2_ledger_event",
    "assert_no_embedded_secrets",
    "evaluate_opportunities",
    "get_axis",
    "load_grid",
    "plan_allocation_burn",
    "resolve_default_grid_path",
    "verify_cited_submission",
]
