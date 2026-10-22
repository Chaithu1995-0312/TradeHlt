"""Research-only array parity for the frozen confirmed-position exit contract.

Not imported by src/core, src/engines, src/runtime, or any production config.
Grants no promotion authority and no economic claim.
"""

from research.gpu.exit_parity import (
    FROZEN_SHA256,
    backend_status,
    compare_frozen,
    require_backend,
    walk_cases,
)

__all__ = [
    "FROZEN_SHA256",
    "backend_status",
    "compare_frozen",
    "require_backend",
    "walk_cases",
]
