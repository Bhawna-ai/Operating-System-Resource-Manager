"""Input validation shared by every module (Phase 4: robust validation)."""

class ValidationError(ValueError):
    """Raised when user-supplied or file-supplied input is invalid."""


def to_int(value, name, minimum=None, maximum=None):
    if isinstance(value, bool):
        raise ValidationError(f"{name} must be an integer, got boolean")
    if isinstance(value, float):
        if not value.is_integer():
            raise ValidationError(f"{name} must be a whole number, got {value}")
        value = int(value)
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        raise ValidationError(f"{name} must be an integer, got {value!r}") from None
    if minimum is not None and number < minimum:
        raise ValidationError(f"{name} must be >= {minimum}, got {number}")
    if maximum is not None and number > maximum:
        raise ValidationError(f"{name} must be <= {maximum}, got {number}")
    return number


def to_int_list(values, name, minimum=None, maximum=None, allow_empty=False):
    if isinstance(values, str):
        values = values.replace(",", " ").split()
    if not isinstance(values, (list, tuple)):
        raise ValidationError(f"{name} must be a list of integers")
    if not values and not allow_empty:
        raise ValidationError(f"{name} must not be empty")
    return [to_int(v, f"{name}[{i}]", minimum, maximum) for i, v in enumerate(values)]


# ---------------------------------------------------------------- scheduling
def validate_quantum(q):
    return to_int(q, "time quantum", 1, 1000)


def validate_processes(raw):
    if not isinstance(raw, list) or not raw:
        raise ValidationError("process list must be a non-empty list")
    if len(raw) > 1000:
        raise ValidationError("at most 1000 processes are supported")
    seen, clean = set(), []
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            raise ValidationError(f"process #{i + 1} must be an object")
        pid = str(item.get("pid", "")).strip()
        if not pid:
            raise ValidationError(f"process #{i + 1} has no pid")
        if pid in seen:
            raise ValidationError(f"duplicate pid {pid!r}")
        seen.add(pid)
        clean.append({
            "pid": pid,
            "arrival": to_int(item.get("arrival"), f"{pid}.arrival", 0, 10**6),
            "burst": to_int(item.get("burst"), f"{pid}.burst", 1, 10**6),
            "priority": to_int(item.get("priority", 0), f"{pid}.priority", 0, 10**6),
        })
    return clean


# -------------------------------------------------------------------- memory
def validate_frames(frames):
    return to_int(frames, "frame count", 1, 64)


def validate_reference_string(refs):
    return to_int_list(refs, "reference string", 0, 10**6)


def validate_partitions(sizes, requests):
    return (to_int_list(sizes, "partition sizes", 1, 10**9),
            to_int_list(requests, "memory requests", 1, 10**9))


# ------------------------------------------------------------------ deadlock
def validate_banker(data):
    try:
        avail, mx, alloc = data["available"], data["max"], data["allocation"]
    except (KeyError, TypeError):
        raise ValidationError("banker data needs available, max, allocation") from None
    avail = to_int_list(avail, "available", 0)
    m = len(avail)
    if not isinstance(mx, list) or not isinstance(alloc, list) or not mx:
        raise ValidationError("max/allocation must be non-empty matrices")
    if len(mx) != len(alloc):
        raise ValidationError("max and allocation need the same number of rows")
    mx = [to_int_list(r, f"max[{i}]", 0) for i, r in enumerate(mx)]
    alloc = [to_int_list(r, f"allocation[{i}]", 0) for i, r in enumerate(alloc)]
    for i in range(len(mx)):
        if len(mx[i]) != m or len(alloc[i]) != m:
            raise ValidationError(f"row {i} must have {m} resource columns")
        if any(a > b for a, b in zip(alloc[i], mx[i])):
            raise ValidationError(f"allocation exceeds max for process {i}")
    return {"available": avail, "max": mx, "allocation": alloc}


def validate_detection(data):
    try:
        avail, alloc, req = data["available"], data["allocation"], data["request"]
    except (KeyError, TypeError):
        raise ValidationError("detection data needs available, allocation, request") from None
    avail = to_int_list(avail, "available", 0)
    alloc = [to_int_list(r, f"allocation[{i}]", 0) for i, r in enumerate(alloc)]
    req = [to_int_list(r, f"request[{i}]", 0) for i, r in enumerate(req)]
    if not alloc or len(alloc) != len(req):
        raise ValidationError("allocation and request need equal, non-zero rows")
    if any(len(r) != len(avail) for r in alloc + req):
        raise ValidationError("every row must match the number of resource types")
    return {"available": avail, "allocation": alloc, "request": req}


# ---------------------------------------------------------------------- disk
def validate_disk(requests, head, size, direction="right"):
    size = to_int(size, "disk size", 2, 10**6)
    head = to_int(head, "head position", 0, size - 1)
    requests = to_int_list(requests, "disk requests", 0, size - 1)
    direction = str(direction).strip().lower()
    if direction not in ("left", "right"):
        raise ValidationError("direction must be 'left' or 'right'")
    return requests, head, size, direction
