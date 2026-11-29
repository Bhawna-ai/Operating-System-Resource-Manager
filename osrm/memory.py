"""Module 2 - Memory management: page replacement + contiguous allocation."""
from . import validators as V


def _finish(name, refs, frames, steps):
    faults = sum(1 for s in steps if s["fault"])
    return {"algorithm": name, "frames": frames, "faults": faults,
            "hits": len(refs) - faults, "fault_rate": faults / len(refs), "steps": steps}


def _step(ref, mem, fault, evicted=None):
    return {"ref": ref, "frames": list(mem), "fault": fault, "evicted": evicted}


def fifo(refs, frames):
    refs, frames = V.validate_reference_string(refs), V.validate_frames(frames)
    mem, steps = [], []
    for r in refs:
        if r in mem:
            steps.append(_step(r, mem, False)); continue
        ev = mem.pop(0) if len(mem) == frames else None
        mem.append(r)
        steps.append(_step(r, mem, True, ev))
    return _finish("FIFO", refs, frames, steps)


def lru(refs, frames):
    refs, frames = V.validate_reference_string(refs), V.validate_frames(frames)
    mem, steps = [], []                      # ordered least -> most recently used
    for r in refs:
        if r in mem:
            mem.remove(r); mem.append(r)
            steps.append(_step(r, mem, False)); continue
        ev = mem.pop(0) if len(mem) == frames else None
        mem.append(r)
        steps.append(_step(r, mem, True, ev))
    return _finish("LRU", refs, frames, steps)


def optimal(refs, frames):
    refs, frames = V.validate_reference_string(refs), V.validate_frames(frames)
    mem, steps = [], []
    for i, r in enumerate(refs):
        if r in mem:
            steps.append(_step(r, mem, False)); continue
        ev = None
        if len(mem) == frames:
            def next_use(p):
                try:
                    return refs.index(p, i + 1)
                except ValueError:
                    return float("inf")
            ev = max(mem, key=next_use)
            mem.remove(ev)
        mem.append(r)
        steps.append(_step(r, mem, True, ev))
    return _finish("OPT", refs, frames, steps)


def run_replacement(refs, frames):
    return {"FIFO": fifo(refs, frames), "LRU": lru(refs, frames), "OPT": optimal(refs, frames)}


def fault_curve(refs, max_frames):
    """Page faults for 1..max_frames frames, per algorithm (for charts/Belady)."""
    curve = {"FIFO": [], "LRU": [], "OPT": []}
    for n in range(1, max_frames + 1):
        for name, res in run_replacement(refs, n).items():
            curve[name].append((n, res["faults"]))
    return curve


def belady_anomaly(curve):
    pts = curve["FIFO"]
    return [(a[0], a[1], b[0], b[1]) for a, b in zip(pts, pts[1:]) if b[1] > a[1]]


# ----------------------------------------------------- contiguous allocation
def allocate(strategy, partitions, requests):
    """Dynamic partitioning with hole splitting. strategy: first|best|worst."""
    if strategy not in ("first", "best", "worst"):
        raise V.ValidationError(f"unknown strategy {strategy!r}")
    partitions, requests = V.validate_partitions(partitions, requests)
    holes, rows = list(partitions), []
    for req in requests:
        fits = [i for i, h in enumerate(holes) if h >= req]
        if not fits:
            rows.append({"request": req, "hole": None, "failed": True,
                         "external_frag": sum(holes) >= req})
            continue
        idx = (fits[0] if strategy == "first" else
               min(fits, key=lambda i: (holes[i], i)) if strategy == "best" else
               max(fits, key=lambda i: (holes[i], -i)))
        rows.append({"request": req, "hole": idx, "hole_size": holes[idx],
                     "failed": False, "external_frag": False})
        holes[idx] -= req
    return {"strategy": strategy, "rows": rows, "holes_left": holes,
            "free_total": sum(holes), "largest_hole": max(holes),
            "failed": sum(r["failed"] for r in rows),
            "external_frag_cases": sum(r["external_frag"] for r in rows)}
