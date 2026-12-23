"""
required_frameworks.py — the six frameworks the owner made mandatory (2026-12-23).

They are base dependencies in pyproject.toml. Tracking code imports this module's check, so an install
without them stops with the fix instead of quietly recording less. A store or service that is down is
different: that is reported by the caller (for example MirrorError or the gate's MLflow status FAILED).
"""
from __future__ import annotations

import importlib.util

REQUIRED = {                                        # import name -> package name
    "chromadb": "chromadb",
    "sentence_transformers": "sentence-transformers",
    "langgraph": "langgraph",
    "mlflow": "mlflow",
    "opentelemetry.sdk": "opentelemetry-sdk",
    "ragas": "ragas",
}


class MissingFrameworks(RuntimeError):
    """At least one required package is not installed."""


def installed(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except ModuleNotFoundError:                     # a parent package is missing
        return False


def require_frameworks() -> None:
    missing = [package for module, package in REQUIRED.items() if not installed(module)]
    if missing:
        raise MissingFrameworks(f"required packages are not installed: {', '.join(missing)}. "
                                "Run this in the TradeHlt folder: pip install -e .")
