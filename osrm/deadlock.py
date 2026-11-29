"""Module 3 - Deadlock: Banker's algorithm (avoidance) + detection."""
from . import validators as V


def need_matrix(mx, alloc):
    return [[m - a for m, a in zip(mr, ar)] for mr, ar in zip(mx, alloc)]


def is_safe(available, alloc, need):
    """Safety algorithm. Returns (safe, sequence, trace)."""
    work, n = list(available), len(alloc)
    finish, seq, trace = [False] * n, [], []
    progressed = True
    while progressed:
        progressed = False
        for i in range(n):
            if not finish[i] and all(x <= w for x, w in zip(need[i], work)):
                trace.append((i, list(work)))
                work = [w + a for w, a in zip(work, alloc[i])]
                finish[i] = True
                seq.append(i)
                progressed = True
    return all(finish), seq, trace


def analyse_state(state):
    state = V.validate_banker(state)
    need = need_matrix(state["max"], state["allocation"])
    safe, seq, trace = is_safe(state["available"], state["allocation"], need)
    return {"need": need, "safe": safe, "sequence": seq, "trace": trace}


def request_resources(state, pid, request):
    """Resource-request algorithm. Mutates `state` only when granted.
    Returns (granted, reason)."""
    n, m = len(state["max"]), len(state["available"])
    pid = V.to_int(pid, "process index", 0, n - 1)
    request = V.to_int_list(request, "request", 0)
    if len(request) != m:
        raise V.ValidationError(f"request needs {m} values, got {len(request)}")
    need = need_matrix(state["max"], state["allocation"])
    if any(r > x for r, x in zip(request, need[pid])):
        return False, "request exceeds the process's declared maximum claim"
    if any(r > a for r, a in zip(request, state["available"])):
        return False, "resources not available - process must wait"
    avail = [a - r for a, r in zip(state["available"], request)]
    alloc = [row[:] for row in state["allocation"]]
    alloc[pid] = [a + r for a, r in zip(alloc[pid], request)]
    safe, seq, _ = is_safe(avail, alloc, need_matrix(state["max"], alloc))
    if not safe:
        return False, "granting would leave the system in an UNSAFE state"
    state["available"], state["allocation"] = avail, alloc
    return True, "granted; safe sequence: " + " -> ".join(f"P{i}" for i in seq)


def detect_deadlock(data):
    """Detection algorithm. Returns list of deadlocked process indices."""
    d = V.validate_detection(data)
    work = list(d["available"])
    finish = [not any(row) for row in d["allocation"]]   # holds nothing => cannot block others
    changed = True
    while changed:
        changed = False
        for i, row in enumerate(d["request"]):
            if not finish[i] and all(r <= w for r, w in zip(row, work)):
                work = [w + a for w, a in zip(work, d["allocation"][i])]
                finish[i] = True
                changed = True
    return [i for i, f in enumerate(finish) if not f]
