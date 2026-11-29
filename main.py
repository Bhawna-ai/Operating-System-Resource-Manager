#!/usr/bin/env python3
"""OSRM - Integrated OS Resource Manager simulator (menu-driven, with Bash integration).

usage:
  python3 main.py                      interactive menu
  python3 main.py --batch              run every module non-interactively
  python3 main.py --input my.json --outdir results --batch
"""
import argparse
import json
import sys
from pathlib import Path

from osrm import analysis as A
from osrm import validators as V
from osrm.bashbridge import BashIntegrationError, run_script
from osrm.logger import get_logger, log_path

ROOT = Path(__file__).resolve().parent
DEFAULT_INPUT = ROOT / "data" / "sample_input.json"
log = get_logger()

MENU = """
================ OS RESOURCE MANAGER ================
 1. Process scheduling      (FCFS/SJF/SRTF/Priority/RR)
 2. Page replacement        (FIFO/LRU/Optimal)
 3. Contiguous allocation   (First/Best/Worst fit)
 4. Deadlock                (Banker's + detection)
 5. Disk scheduling         (FCFS/SSTF/SCAN/C-SCAN/LOOK/C-LOOK)
 6. Run FULL analysis       (tables, CSV, charts -> outputs/)
 7. Host system snapshot    (Bash)
 8. Activity-log summary    (Bash)
 9. Load a different input file
 0. Exit
======================================================"""


def load_data(path):
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise V.ValidationError(f"input file not found: {path}") from None
    except json.JSONDecodeError as exc:
        raise V.ValidationError(f"{path.name} is not valid JSON: {exc}") from None
    missing = [k for k in ("scheduling", "memory", "deadlock", "disk") if k not in data]
    if missing:
        raise V.ValidationError(f"input file lacks section(s): {', '.join(missing)}")
    log.info("loaded input file %s", path)
    return data


def ask(prompt, default, convert, max_tries=5):
    """Prompt with default (Enter); re-ask on invalid input."""
    for _ in range(max_tries):
        raw = input(f"{prompt} [default {default}]: ").strip()
        if raw == "":
            return default
        try:
            return convert(raw)
        except V.ValidationError as exc:
            print(f"  ! Invalid input: {exc}")
            log.warning("invalid user input for '%s': %r (%s)", prompt, raw, exc)
    print("  Too many invalid attempts - using the default.")
    return default


def handle_choice(choice, state):
    data = state["data"]
    if choice == "1":
        q = ask("Time quantum for Round Robin", data["scheduling"].get("quantum", 2), V.validate_quantum)
        print(A.report_scheduling(data["scheduling"], q)[0])
    elif choice == "2":
        n = ask("Number of frames", data["memory"].get("frames", 3), V.validate_frames)
        print(A.report_replacement(data["memory"], n)[0])
    elif choice == "3":
        print(A.report_allocation(data["memory"])[0])
    elif choice == "4":
        print(A.report_deadlock(data["deadlock"])[0])
    elif choice == "5":
        size = data["disk"]["size"]
        head = ask("Initial head position", data["disk"]["head"], lambda s: V.to_int(s, "head", 0, size - 1))
        direction = ask("Direction (left/right)", data["disk"].get("direction", "right"),
                        lambda s: V.validate_disk([0], 0, size, s)[3])
        print(A.report_disk(data["disk"], head, direction)[0])
    elif choice == "6":
        text, files = A.full_analysis(data, state["outdir"])
        print(text)
        print(f"\nFiles written to {state['outdir']}: {', '.join(files)}")
    elif choice == "7":
        print(run_script("sysinfo.sh"))
    elif choice == "8":
        print(run_script("log_summary.sh", log_path()))
    elif choice == "9":
        state["data"] = load_data(ask("Path to JSON input file", str(DEFAULT_INPUT), str))
        print("  Input loaded.")
    else:
        print("  ! Unknown option - please enter a number from 0 to 9.")
        log.warning("unknown menu option %r", choice)


def interactive(state):
    log.info("interactive session started")
    while True:
        print(MENU)
        try:
            choice = input("Select option: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nInput closed - exiting.")
            break
        if choice == "0":
            break
        try:
            handle_choice(choice, state)
        except (V.ValidationError, BashIntegrationError) as exc:
            print(f"  ! Error: {exc}")
            log.error("%s", exc)
        except (EOFError, KeyboardInterrupt):
            print("\nInput closed - exiting.")
            break
        except Exception as exc:                      # last-resort guard: never crash the menu
            print(f"  ! Unexpected error: {exc}")
            log.exception("unexpected error")
    log.info("interactive session ended")
    print("Goodbye.")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Integrated OS resource-management simulator")
    ap.add_argument("--input", default=str(DEFAULT_INPUT), help="JSON input file")
    ap.add_argument("--outdir", default=str(ROOT / "outputs"), help="where reports/charts go")
    ap.add_argument("--batch", action="store_true", help="run everything without the menu")
    args = ap.parse_args(argv)
    try:
        state = {"data": load_data(args.input), "outdir": args.outdir}
    except V.ValidationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        log.error("%s", exc)
        return 2
    if args.batch:
        try:
            text, files = A.full_analysis(state["data"], args.outdir)
            print(text)
            print("\n=== HOST SNAPSHOT (Bash) ===")
            print(run_script("sysinfo.sh"))
            print(f"Files written to {args.outdir}: {', '.join(files)}")
        except (V.ValidationError, BashIntegrationError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            log.error("%s", exc)
            return 1
        return 0
    interactive(state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
