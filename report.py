"""Build comparable reports, failing closed on any unexpected outcome."""

import json, os, sys, subprocess
from pathlib import Path
import xml.etree.ElementTree as ET

expected = {
    "limit": {"exact_balance"},
    "retry": {"retry_returns_receipt"},
    "rounding": {
        "total_conserved[one-cent]",
        "total_conserved[99-cents]",
        "total_conserved[mixed]",
        "transfer_feedback[small-change]",
    },
    "clean": set(),
}


def execute(mode):
    path = f"{mode}.xml"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "tests",
            "-q",
            "--tb=short",
            f"--junitxml={path}",
        ],
        env=dict(os.environ, TF_FAULT=mode),
    )
    root = ET.parse(path)
    rows = []
    for item in root.iter("testcase"):
        assert item.find("error") is None and item.find("skipped") is None, item.attrib
        name = item.get("name").removeprefix("test_")
        layer = item.get("classname").split("test_")[-1]
        rows.append(
            dict(
                name=name,
                layer=layer,
                ms=round(float(item.get("time")) * 1000),
                failed=item.find("failure") is not None,
            )
        )
    failed = {r["name"] for r in rows if r["failed"]}
    if (
        len(rows) < 22
        or failed != expected[mode]
        or result.returncode != int(bool(failed))
    ):
        raise SystemExit(f"Unexpected outcomes for {mode}: {failed}")
    return dict(mode=mode, seconds=float(root.find("testsuite").get("time")), rows=rows)


if __name__ == "__main__":
    runs = [execute(mode) for mode in expected]
    Path("src/runs.json").write_text(json.dumps(runs, indent=2) + "\n")
    print("All injected faults detected. Clean suite passed.")
