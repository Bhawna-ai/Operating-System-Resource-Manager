"""Integration layer: runs modules on a dataset, builds text reports, tables, charts."""
import copy
from pathlib import Path

from . import deadlock as D, disk as K, memory as M, scheduler as S
from . import reporting as R, validators as V
from .logger import get_logger

log = get_logger()
f2 = lambda x: f"{x:.2f}"


# ------------------------------------------------------------------ scheduling
def summary_rows(results):
    return [[n, f2(r["avg_waiting"]), f2(r["avg_turnaround"]), f2(r["avg_response"]),
             f"{r['cpu_utilization']:.1f}%", f"{r['throughput']:.3f}"]
            for n, r in results.items()]


SUMMARY_HEAD = ["Algorithm", "Avg wait", "Avg turnaround", "Avg response", "CPU util", "Throughput"]


def report_scheduling(sched, quantum=None, show_gantt=True):
    procs = S.make_processes(sched["processes"])
    q = V.validate_quantum(sched.get("quantum", 2) if quantum is None else quantum)
    results = S.run_all(procs, q)
    out = [f"=== PROCESS SCHEDULING (quantum={q}) ==="]
    out.append(R.format_table(["PID", "Arrival", "Burst", "Priority"],
                              [[p.pid, p.arrival, p.burst, p.priority] for p in procs], "Input workload"))
    for name, r in results.items():
        out.append(f"\n-- {name} --")
        if show_gantt:
            out.append(R.gantt_text(r["gantt"]))
        out.append(R.format_table(
            ["PID", "Start", "Finish", "Wait", "Turnaround", "Response"],
            [[x["pid"], x["start"], x["finish"], x["waiting"], x["turnaround"], x["response"]]
             for x in r["per_process"]]))
    out.append("\n" + R.format_table(SUMMARY_HEAD, summary_rows(results), "Summary"))
    best = min(results.values(), key=lambda r: r["avg_waiting"])
    worst = max(results.values(), key=lambda r: r["avg_waiting"])
    quick = min(results.values(), key=lambda r: r["avg_response"])
    out.append(f"Observation: lowest avg waiting = {best['algorithm']} ({f2(best['avg_waiting'])}); "
               f"highest = {worst['algorithm']} ({f2(worst['avg_waiting'])}); "
               f"best response = {quick['algorithm']} ({f2(quick['avg_response'])}).")
    log.info("scheduling run: %d processes, quantum=%d, best=%s", len(procs), q, best["algorithm"])
    return "\n".join(out), results


# ---------------------------------------------------------------------- memory
def report_replacement(mem, frames=None):
    refs = V.validate_reference_string(mem["reference_string"])
    n = V.validate_frames(mem.get("frames", 3) if frames is None else frames)
    results = M.run_replacement(refs, n)
    out = [f"=== PAGE REPLACEMENT ({n} frames) ===", "Reference string: " + " ".join(map(str, refs))]
    for name, r in results.items():
        rows = [[i + 1, s["ref"], " ".join(map(str, s["frames"])), "FAULT" if s["fault"] else "hit",
                 "-" if s["evicted"] is None else s["evicted"]] for i, s in enumerate(r["steps"])]
        out.append("\n" + R.format_table(["Step", "Page", "Frames", "Result", "Evicted"], rows, f"-- {name} trace --"))
    out.append("\n" + R.format_table(
        ["Algorithm", "Faults", "Hits", "Fault rate"],
        [[k, r["faults"], r["hits"], f"{100 * r['fault_rate']:.1f}%"] for k, r in results.items()],
        "Summary"))
    log.info("page replacement: frames=%d faults=%s", n, {k: r["faults"] for k, r in results.items()})
    return "\n".join(out), results


def report_allocation(mem):
    allocs = {s: M.allocate(s, mem["partitions"], mem["requests"]) for s in ("first", "best", "worst")}
    out = [f"=== CONTIGUOUS ALLOCATION ===", f"Free holes: {mem['partitions']}   Requests: {mem['requests']}"]
    for s, a in allocs.items():
        rows = [[r["request"], "FAILED" + (" (external fragmentation)" if r["external_frag"] else "")
                 if r["failed"] else f"hole #{r['hole']} (size {r['hole_size']})"] for r in a["rows"]]
        out.append("\n" + R.format_table(["Request", "Placement"], rows, f"-- {s.upper()}-FIT --"))
        out.append(f"Holes left: {a['holes_left']}  free={a['free_total']}  largest={a['largest_hole']}")
    out.append("\n" + R.format_table(
        ["Strategy", "Failed", "Ext. frag cases", "Free total", "Largest hole"],
        [[s, a["failed"], a["external_frag_cases"], a["free_total"], a["largest_hole"]] for s, a in allocs.items()],
        "Summary"))
    log.info("allocation: failed=%s", {s: a["failed"] for s, a in allocs.items()})
    return "\n".join(out), allocs


# -------------------------------------------------------------------- deadlock
def report_deadlock(dl):
    state = copy.deepcopy(V.validate_banker(dl["banker"]))
    a = D.analyse_state(state)
    P = lambda i: f"P{i}"
    out = ["=== DEADLOCK: BANKER'S ALGORITHM ==="]
    out.append(R.format_table(["Process", "Max", "Allocation", "Need"],
                              [[P(i), state["max"][i], state["allocation"][i], a["need"][i]]
                               for i in range(len(state["max"]))],
                              f"Initial state, Available = {state['available']}"))
    out.append("Safety check: " + ("SAFE, sequence <" + ", ".join(P(i) for i in a["sequence"]) + ">"
                                   if a["safe"] else "UNSAFE"))
    for i, work in a["trace"]:
        out.append(f"   run {P(i)} with Work={work}")
    out.append("\nResource requests (applied in order, state changes when granted):")
    rows = []
    for req in dl.get("requests", []):
        ok, why = D.request_resources(state, req["pid"], req["request"])
        rows.append([P(req["pid"]), req["request"], "GRANTED" if ok else "DENIED", why])
        log.info("banker request P%s %s -> %s", req["pid"], req["request"], "granted" if ok else "denied")
    if rows:
        out.append(R.format_table(["Process", "Request", "Decision", "Reason"], rows))
    out.append(f"Available after requests: {state['available']}")
    out.append("\n=== DEADLOCK: DETECTION ===")
    stuck = D.detect_deadlock(dl["detection"])
    out.append("Deadlocked processes: " + (", ".join(P(i) for i in stuck) if stuck else "none"))
    log.info("deadlock detection result: %s", stuck)
    return "\n".join(out), {"safe": a["safe"], "sequence": a["sequence"], "deadlocked": stuck, "requests": rows}


# ------------------------------------------------------------------------ disk
def report_disk(dk, head=None, direction=None):
    head = dk["head"] if head is None else head
    direction = dk.get("direction", "right") if direction is None else direction
    results = K.run_all(dk["requests"], head, dk["size"], direction)
    h = V.validate_disk(dk["requests"], head, dk["size"], direction)[1]
    out = [f"=== DISK SCHEDULING (head={h}, size={dk['size']}, direction={direction}) ===",
           f"Requests: {dk['requests']}"]
    out.append(R.format_table(["Algorithm", "Head path", "Total movement"],
                              [[n, " -> ".join(map(str, [h] + r["path"])), r["total"]]
                               for n, r in results.items()]))
    best = min(results.values(), key=lambda r: r["total"])
    out.append(f"Observation: lowest movement = {best['algorithm']} ({best['total']} cylinders).")
    log.info("disk run: head=%d best=%s", h, best["algorithm"])
    return "\n".join(out), results


# ------------------------------------------------------------------ full run
def full_analysis(data, outdir, quantum=None, frames=None):
    """Run every module on the dataset; write report, CSVs, charts. Returns (text, files)."""
    out_dir = Path(outdir); out_dir.mkdir(parents=True, exist_ok=True)
    files, parts = [], []
    log.info("full analysis started -> %s", out_dir)

    t, res = report_scheduling(data["scheduling"], quantum); parts.append(t)
    R.write_csv(out_dir / "scheduling_metrics.csv", SUMMARY_HEAD, summary_rows(res))
    R.chart_scheduling(res, out_dir / "chart_scheduling.png", "Scheduling comparison - sample workload")
    R.chart_gantt(res, out_dir / "chart_gantt.png")

    extra = ["\n=== SCHEDULING ON ADDITIONAL DATASETS ==="]
    q = V.validate_quantum(data["scheduling"].get("quantum", 2) if quantum is None else quantum)
    for wname, wl in data["scheduling"].get("extra_workloads", {}).items():
        r2 = S.run_all(S.make_processes(wl), q)
        extra.append(R.format_table(SUMMARY_HEAD, summary_rows(r2), f"Workload '{wname}'"))
        R.chart_scheduling(r2, out_dir / f"chart_scheduling_{wname}.png", f"Scheduling - {wname} workload")
    parts.append("\n".join(extra))

    mem = data["memory"]
    t, _ = report_replacement(mem, frames); parts.append(t)
    curve = M.fault_curve(mem["reference_string"], mem.get("max_frames", 7))
    R.write_csv(out_dir / "page_faults_vs_frames.csv", ["Frames", "FIFO", "LRU", "OPT"],
                [[curve["FIFO"][i][0]] + [curve[a][i][1] for a in ("FIFO", "LRU", "OPT")]
                 for i in range(len(curve["FIFO"]))])
    R.chart_page_faults(curve, out_dir / "chart_page_faults.png")
    bcurve = M.fault_curve(mem["belady_string"], 6)
    R.chart_page_faults(bcurve, out_dir / "chart_belady.png", "Belady's anomaly (FIFO) - classic string")
    anomalies = M.belady_anomaly(bcurve)
    parts.append("=== PAGE-FAULT CURVES ===\n" + R.format_table(
        ["Frames", "FIFO", "LRU", "OPT"],
        [[curve["FIFO"][i][0]] + [curve[a][i][1] for a in ("FIFO", "LRU", "OPT")]
         for i in range(len(curve["FIFO"]))], "Reference string of the sample dataset")
        + "\nBelady check on string " + " ".join(map(str, mem["belady_string"])) + ": "
        + ("; ".join(f"FIFO faults rise {b}->{d} when frames go {a}->{c}" for a, b, c, d in anomalies)
           if anomalies else "no anomaly found"))

    t, allocs = report_allocation(mem); parts.append(t)
    R.chart_fragmentation(allocs, out_dir / "chart_allocation.png")

    t, _ = report_deadlock(data["deadlock"]); parts.append(t)

    t, dres = report_disk(data["disk"]); parts.append(t)
    R.write_csv(out_dir / "disk_scheduling.csv", ["Algorithm", "TotalMovement"],
                [[n, r["total"]] for n, r in dres.items()])
    R.chart_disk(dres, out_dir / "chart_disk.png")

    text = "\n\n".join(parts)
    (out_dir / "analysis_report.txt").write_text(text + "\n", encoding="utf-8")
    files = sorted(p.name for p in out_dir.iterdir())
    log.info("full analysis finished: %d files", len(files))
    return text, files
