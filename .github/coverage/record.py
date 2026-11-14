"""Record per-file CI coverage and normalize Cobertura paths for Sonar."""

import argparse
import json
import os
import subprocess
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree

import coverage

ROOTS = ("src", "scripts", "tools", "mt5_analytics", "multi_llm")


def source_files():
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--", *ROOTS]
    ).decode("utf-8").split("\0")
    for path in sorted(set(paths)):
        file = PurePosixPath(path)
        if file.suffix == ".py" and "tests" not in file.parts:
            if not file.name.startswith("test_") and file.name != "conftest.py":
                yield path


def export_xml(path, measured):
    cov = coverage.Coverage()
    # Use one source base at report time so XML names retain their repository prefixes.
    cov.set_option("run:source", ["."])
    cov.load()
    cov.xml_report(outfile=str(path))
    files = [item.attrib["filename"] for item in ElementTree.parse(path).findall(".//class")]
    if len(files) != len(measured) or set(files) != measured:
        raise ValueError("Cobertura file inventory differs from coverage.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--test-outcome", required=True)
    args = parser.parse_args()
    directory = args.directory
    report = json.loads((directory / "coverage.json").read_text(encoding="utf-8"))
    measured = {Path(path).as_posix(): data for path, data in report["files"].items()}
    inventory = set(source_files())
    if measured.keys() - inventory:
        raise ValueError(f"Unexpected source paths: {sorted(measured.keys() - inventory)}")

    export_xml(directory / "coverage.xml", measured.keys())
    provenance = {"commit": args.commit, "scope": "erp-harness",
                  "test_outcome": args.test_outcome,
                  "run_id": os.getenv("GITHUB_RUN_ID"), "attempt": os.getenv("GITHUB_RUN_ATTEMPT")}
    with (directory / "coverage-per-file.jsonl").open("w", encoding="utf-8") as output:
        for path in sorted(inventory):
            record = {"path": path, **provenance}
            if path in measured:
                data = measured[path]
                record.update(status="reported", summary=data["summary"],
                              missing_lines=data["missing_lines"],
                              missing_branches=data["missing_branches"])
            else:
                record.update(status="unreported")
            output.write(json.dumps(record) + "\n")
    unreported = inventory - measured.keys()
    if unreported:
        raise ValueError(f"Unreported Python files: {sorted(unreported)}")


if __name__ == "__main__":
    main()
