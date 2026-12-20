"""Run from the repository root with uv run --frozen python -m evaluation."""

import argparse
import subprocess
import sys
from collections import Counter
from pathlib import Path
from uuid import uuid4

from defusedxml import ElementTree

from . import run


def main():
    parser = argparse.ArgumentParser(description="Medlynx evaluation. No email delivery.")
    commands = parser.add_subparsers(dest="command", required=True)
    bench = commands.add_parser("benchmark")
    bench.add_argument("--split", choices=["development", "heldout"], required=True)
    bench.add_argument("--mode", choices=["rules", "hybrid"], required=True)
    commands.add_parser("original")
    commands.add_parser("pubmed")
    commands.add_parser("critic")
    commands.add_parser("reliability")
    trace = commands.add_parser("traces")
    trace.add_argument(
        "--publish",
        action="store_true",
        help="Upload the two demonstration traces to LangSmith and verify readback",
    )
    args = parser.parse_args()
    match args.command:
        case "benchmark":
            run.benchmark(args.split, args.mode)
        case "original":
            run.original()
        case "pubmed":
            run.live()
        case "critic":
            from .challenge import challenge

            run.save(
                "critic-after",
                {**run.metadata("development", "rules"), "stage": "after", **challenge()},
            )
        case "traces":
            from .traces import demos

            demos(args.publish)
        case "reliability":
            report = Path(".medlynx") / f"tests-{uuid4()}.xml"
            report.parent.mkdir(exist_ok=True)
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "-q",
                    "--tb=line",
                    "-W",
                    "error::UserWarning",
                    f"--junitxml={report}",
                    "--basetemp",
                    f".medlynx/pytest-{uuid4()}",
                ],
                check=False,
            )
            cases = {}
            totals = Counter()
            for case in ElementTree.parse(report).iter("testcase"):
                test = case.attrib["classname"] + "." + case.attrib["name"].split("[")[0]
                result = next(
                    (x.tag for x in case if x.tag in {"failure", "error", "skipped"}), "passed"
                )
                cases.setdefault(test, Counter())[result] += 1
                totals[result] += 1
            run.save(
                "reliability",
                {**run.metadata("regression", "pytest"), "totals": totals, "tests": cases},
            )
            raise SystemExit(completed.returncode)


if __name__ == "__main__":
    main()
