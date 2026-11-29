"""Module 1 - CPU scheduling: FCFS, SJF, SRTF, Priority, Round Robin.

Every algorithm only produces a Gantt chart (list of (pid, start, end));
`build_result` derives all metrics from it, so metrics are computed one way.
Priority: a LOWER number means HIGHER priority.
"""
from collections import deque
from dataclasses import dataclass

from . import validators as V

IDLE = "IDLE"


@dataclass(frozen=True)
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int = 0


def make_processes(raw):
    return [Process(**d) for d in V.validate_processes(raw)]


def _add(gantt, pid, start, end):
    if end <= start:
        return
    if gantt and gantt[-1][0] == pid and gantt[-1][2] == start:
        gantt[-1] = (pid, gantt[-1][1], end)
    else:
        gantt.append((pid, start, end))


def _nonpreemptive(procs, key):
    pending = sorted(procs, key=lambda p: (p.arrival, p.pid))
    t, gantt = 0, []
    while pending:
        ready = [p for p in pending if p.arrival <= t]
        if not ready:
            nxt = min(p.arrival for p in pending)
            _add(gantt, IDLE, t, nxt)
            t = nxt
            continue
        p = min(ready, key=key)
        pending.remove(p)
        _add(gantt, p.pid, t, t + p.burst)
        t += p.burst
    return gantt


def fcfs(procs):
    return _nonpreemptive(procs, lambda p: (p.arrival, p.pid))


def sjf(procs):
    return _nonpreemptive(procs, lambda p: (p.burst, p.arrival, p.pid))


def priority(procs):
    return _nonpreemptive(procs, lambda p: (p.priority, p.arrival, p.pid))


def srtf(procs):
    rem = {p.pid: p.burst for p in procs}
    t, gantt = 0, []
    while any(rem.values()):
        ready = [p for p in procs if p.arrival <= t and rem[p.pid] > 0]
        if not ready:
            nxt = min(p.arrival for p in procs if rem[p.pid] > 0)
            _add(gantt, IDLE, t, nxt)
            t = nxt
            continue
        p = min(ready, key=lambda p: (rem[p.pid], p.arrival, p.pid))
        future = [q.arrival for q in procs if q.arrival > t]
        run = rem[p.pid] if not future else min(rem[p.pid], min(future) - t)
        _add(gantt, p.pid, t, t + run)
        rem[p.pid] -= run
        t += run
    return gantt


def round_robin(procs, quantum):
    quantum = V.validate_quantum(quantum)
    order = sorted(procs, key=lambda p: (p.arrival, p.pid))
    rem = {p.pid: p.burst for p in order}
    queue, gantt, t, i, done = deque(), [], 0, 0, 0
    while done < len(order):
        while i < len(order) and order[i].arrival <= t:
            queue.append(order[i]); i += 1
        if not queue:
            nxt = order[i].arrival
            _add(gantt, IDLE, t, nxt)
            t = nxt
            continue
        p = queue.popleft()
        run = min(quantum, rem[p.pid])
        _add(gantt, p.pid, t, t + run)
        t += run
        rem[p.pid] -= run
        while i < len(order) and order[i].arrival <= t:   # arrivals during slice
            queue.append(order[i]); i += 1
        if rem[p.pid] > 0:
            queue.append(p)
        else:
            done += 1
    return gantt


def build_result(name, procs, gantt):
    per, busy = [], 0
    for p in sorted(procs, key=lambda p: p.pid):
        segs = [s for s in gantt if s[0] == p.pid]
        finish, first = segs[-1][2], segs[0][1]
        turnaround = finish - p.arrival
        per.append({"pid": p.pid, "start": first, "finish": finish,
                    "waiting": turnaround - p.burst, "turnaround": turnaround,
                    "response": first - p.arrival})
        busy += sum(e - s for _, s, e in segs)
    assert busy == sum(p.burst for p in procs), "burst time not conserved"
    total, n = gantt[-1][2], len(procs)
    avg = lambda k: sum(r[k] for r in per) / n
    return {"algorithm": name, "gantt": gantt, "per_process": per,
            "avg_waiting": avg("waiting"), "avg_turnaround": avg("turnaround"),
            "avg_response": avg("response"),
            "cpu_utilization": 100.0 * busy / total, "throughput": n / total,
            "makespan": total}


def run_all(procs, quantum):
    algos = {"FCFS": fcfs(procs), "SJF": sjf(procs), "SRTF": srtf(procs),
             "Priority": priority(procs), f"RR(q={quantum})": round_robin(procs, quantum)}
    return {n: build_result(n, procs, g) for n, g in algos.items()}
