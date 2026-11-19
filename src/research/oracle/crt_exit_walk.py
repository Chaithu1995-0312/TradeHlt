"""Compatibility alias for execution.primitives.crt_exit_walk.

Implementation and module state live in the kernel package. This path preserves
existing imports, private helpers, monkeypatch targets and serialized objects.
"""
from importlib import import_module as _import_module
import sys as _sys

_canonical = _import_module("execution.primitives.crt_exit_walk")
_sys.modules[__name__] = _canonical
