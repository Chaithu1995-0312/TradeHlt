"""Research-only GPU work: array parity for the frozen confirmed-position exit contract,
array backends and independent CPU-engine batching. No search API.

Not imported by src/core, src/engines, src/runtime, or any production config.
Grants no promotion authority and no economic claim.
"""

from research.gpu.arrays import ArrayBackend, get_backend
from research.gpu.barrier import barrier_backend
from research.gpu.exit_parity import (
    FROZEN_SHA256,
    backend_status,
    compare_frozen,
    require_backend,
    walk_cases,
)

__all__ = [
    "ArrayBackend",
    "FROZEN_SHA256",
    "backend_status",
    "barrier_backend",
    "compare_frozen",
    "get_backend",
    "require_backend",
    "walk_cases",
]
