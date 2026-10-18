"""Research array backends and independent CPU-engine batching; no search API."""
from .arrays import ArrayBackend, get_backend
from .barrier import barrier_backend

__all__ = ["ArrayBackend", "get_backend", "barrier_backend"]
