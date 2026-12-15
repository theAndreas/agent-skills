"""Runs the guard of no-ai-attribution-guard on every envelope of cases.jsonl.

Each line holds the decision expected ("deny" or "pass"), a name, and the envelope; FIXTURES in it
stands for this folder, which holds the files the commands feed in. Exits 1 on any mismatch.
"""

import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
GUARD = HERE.parents[1] / "hooks" / "no-ai-attribution-guard" / "guard.py"


def main():
    failed = 0
    lines = (HERE / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    for line in lines:
        case = json.loads(line.replace("FIXTURES", str(HERE)))
        run = subprocess.run(
            [sys.executable, "-I", str(GUARD)],
            input=json.dumps(case["envelope"]),
            capture_output=True,
            text=True,
            check=False,
        )
        answer = json.loads(run.stdout or "null")
        got = "deny" if isinstance(answer, dict) and answer.get("decision") == "deny" else "pass"
        if got != case["expect"] or run.stderr:
            failed += 1
            print(f"FAIL {case['case']}: expected {case['expect']}, got {got} {run.stderr.strip()}")
    print(f"{len(lines) - failed} of {len(lines)} cases pass")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
