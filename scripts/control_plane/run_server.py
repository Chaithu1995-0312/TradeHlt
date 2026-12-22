from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from src.control_plane.server import run_server


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CRT Web Control Plane.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--backend", choices=("fastapi", "stdlib"), default=None,
                        help="fastapi (default when installed: pip install tradelatest[control_plane]) or stdlib")
    args = parser.parse_args()
    run_server(host=args.host, port=args.port, backend=args.backend)


if __name__ == "__main__":
    main()
