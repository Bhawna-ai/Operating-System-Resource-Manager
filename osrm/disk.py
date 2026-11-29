"""Module 4 - Disk (storage) scheduling: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK.
Head jumps in C-SCAN / C-LOOK are counted as movement (documented convention)."""
from . import validators as V

ALGORITHMS = ["FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK", "C-LOOK"]


def _movement(head, path):
    total, pos = 0, head
    for p in path:
        total += abs(p - pos)
        pos = p
    return total


def schedule(name, requests, head, size, direction="right"):
    reqs, head, size, direction = V.validate_disk(requests, head, size, direction)
    lower = sorted(r for r in reqs if r < head)
    upper = sorted(r for r in reqs if r >= head)
    right, end = direction == "right", size - 1
    if name == "FCFS":
        path = list(reqs)
    elif name == "SSTF":
        left, pos, path = list(reqs), head, []
        while left:
            nxt = min(left, key=lambda r: (abs(r - pos), r))
            left.remove(nxt); path.append(nxt); pos = nxt
    elif name == "SCAN":
        path = (upper + [end] + lower[::-1]) if right else (lower[::-1] + [0] + upper)
    elif name == "C-SCAN":
        path = (upper + [end, 0] + lower) if right else (lower[::-1] + [0, end] + upper[::-1])
    elif name == "LOOK":
        path = (upper + lower[::-1]) if right else (lower[::-1] + upper)
    elif name == "C-LOOK":
        path = (upper + lower) if right else (lower[::-1] + upper[::-1])
    else:
        raise V.ValidationError(f"unknown disk algorithm {name!r}")
    return {"algorithm": name, "path": path, "total": _movement(head, path)}


def run_all(requests, head, size, direction="right"):
    return {a: schedule(a, requests, head, size, direction) for a in ALGORITHMS}
