"""Observation-only export. Never launches a backtest or chooses active config."""
import argparse
import json

from .record import trace_schema
from .writer import write_trace


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("schema", help="print the generated JSON Schema")
    export = sub.add_parser("export", help="export a recorded run without changing it")
    export.add_argument("run_dir")
    export.add_argument("output_path")
    export.add_argument("--config", help="optional configuration context; remains UNVERIFIED")
    args = parser.parse_args(argv)
    if args.command == "schema":
        print(json.dumps(trace_schema(), indent=2))
    else:
        records = write_trace(args.run_dir, args.output_path, config_path=args.config)
        print(json.dumps({"records": len(records), "identity_status": "UNVERIFIED",
                          "economic_claims_allowed": False}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
