#!/usr/bin/env bash
# One-command driver: checks environment, runs tests, executes the app, saves evidence.
# usage: ./run.sh            (full pipeline)
#        ./run.sh menu       (interactive menu only)
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
PY="${PYTHON:-python3}"
OUT=outputs; mkdir -p "$OUT" logs

command -v "$PY" >/dev/null || { echo "ERROR: python3 not found"; exit 1; }
"$PY" -c 'import sys; sys.exit(sys.version_info < (3, 8))' || { echo "ERROR: Python >= 3.8 required"; exit 1; }
"$PY" -c 'import matplotlib' 2>/dev/null || echo "WARNING: matplotlib missing - charts will be skipped (pip install matplotlib)"

if [ "${1:-}" = "menu" ]; then exec "$PY" main.py; fi

echo "[1/5] Running unit tests ..."
"$PY" -m unittest discover -s tests -v 2>&1 | tee "$OUT/test_results.txt" | tail -n 4

echo "[2/5] Batch run on sample input (traces, CSV, charts) ..."
"$PY" main.py --batch --input data/sample_input.json --outdir "$OUT" | tee "$OUT/execution_trace.txt" >/dev/null

echo "[3/5] Boundary dataset ..."
"$PY" main.py --batch --input data/boundary_input.json --outdir "$OUT/boundary" > "$OUT/boundary_trace.txt"

echo "[4/5] Scripted interactive sessions (menu flow + invalid input) ..."
"$PY" main.py < data/demo_menu_input.txt    > "$OUT/interactive_session_trace.txt"
"$PY" main.py < data/demo_invalid_input.txt > "$OUT/invalid_input_trace.txt"

echo "[5/5] Terminal-style screenshots ..."
mkdir -p "$OUT/screenshots"
grep -E 'Select option|Invalid|Unknown|Error|Goodbye|Too many' "$OUT/invalid_input_trace.txt" | sed 's/^Select option: *//; s/ \[default [^]]*\]:/:/' > "$OUT/invalid_input_summary.txt"
"$PY" - <<'PYEOF'
from pathlib import Path
from osrm.reporting import terminal_screenshot
o = Path("outputs")
for src, name in [("test_results.txt", "tests"), ("invalid_input_summary.txt", "invalid_input"),
                  ("execution_trace.txt", "batch_run"), ("interactive_session_trace.txt", "menu_session")]:
    terminal_screenshot(o / src, o / "screenshots" / f"{name}.png", f"osrm - {name}")
PYEOF
echo "Done. Evidence is in $OUT/ ; activity log in logs/activity.log"
