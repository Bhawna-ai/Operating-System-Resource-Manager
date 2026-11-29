"""Text tables, Gantt strings, CSV export and matplotlib charts."""
import csv
from pathlib import Path


def format_table(headers, rows, title=None):
    srows = [[str(c) for c in r] for r in rows]
    widths = [max([len(h)] + [len(r[i]) for r in srows]) for i, h in enumerate(headers)]
    line = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    fmt = lambda cells: "| " + " | ".join(c.ljust(w) for c, w in zip(cells, widths)) + " |"
    out = ([title] if title else []) + [line, fmt(headers), line] + [fmt(r) for r in srows] + [line]
    return "\n".join(out)


def gantt_text(gantt):
    bar, marks = "|", str(gantt[0][1])
    for pid, _, end in gantt:
        bar += f" {pid} |"
        marks = marks.ljust(len(bar) - 1) + str(end)
    return bar + "\n" + marks


def write_csv(path, headers, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(headers)
        w.writerows(rows)


def _plt():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        return plt
    except ImportError:
        return None


def chart_scheduling(results, path, title="Scheduling comparison"):
    plt = _plt()
    if not plt:
        return False
    names = list(results)
    metrics = [("avg_waiting", "Avg waiting"), ("avg_turnaround", "Avg turnaround"),
               ("avg_response", "Avg response")]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    w = 0.26
    for k, (key, label) in enumerate(metrics):
        xs = [i + (k - 1) * w for i in range(len(names))]
        bars = ax.bar(xs, [results[n][key] for n in names], w, label=label)
        ax.bar_label(bars, fmt="%.1f", fontsize=7)
    ax.set_xticks(range(len(names)), names)
    ax.set_ylabel("Time units")
    ax.set_title(title)
    ax.legend()
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)
    return True


def chart_gantt(results, path):
    plt = _plt()
    if not plt:
        return False
    pids = sorted({p for r in results.values() for p, _, _ in r["gantt"] if p != "IDLE"})
    colors = {p: plt.cm.tab10(i % 10) for i, p in enumerate(pids)}
    fig, axes = plt.subplots(len(results), 1, figsize=(10, 1.1 * len(results) + 1), sharex=True)
    for ax, (name, r) in zip(axes, results.items()):
        for pid, s, e in r["gantt"]:
            if pid == "IDLE":
                continue
            ax.broken_barh([(s, e - s)], (0, 1), facecolors=colors[pid], edgecolor="white")
            ax.text((s + e) / 2, 0.5, pid, ha="center", va="center", fontsize=7, color="white")
        ax.set_yticks([]); ax.set_ylabel(name, rotation=0, ha="right", va="center", fontsize=8)
    axes[-1].set_xlabel("Time")
    fig.suptitle("Gantt charts per algorithm")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)
    return True


def chart_page_faults(curve, path, title="Page faults vs frames"):
    plt = _plt()
    if not plt:
        return False
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for name, pts in curve.items():
        ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", label=name)
    ax.set_xlabel("Number of frames"); ax.set_ylabel("Page faults")
    ax.set_title(title); ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)
    return True


def chart_disk(results, path):
    plt = _plt()
    if not plt:
        return False
    names = list(results)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    bars = ax.bar(names, [results[n]["total"] for n in names], color="tab:blue")
    ax.bar_label(bars)
    ax.set_ylabel("Total head movement (cylinders)")
    ax.set_title("Disk scheduling comparison")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)
    return True


def chart_fragmentation(allocs, path):
    plt = _plt()
    if not plt:
        return False
    names = list(allocs)
    fig, ax = plt.subplots(figsize=(6, 4))
    bars = ax.bar(names, [allocs[n]["failed"] for n in names], color="tab:orange")
    ax.bar_label(bars)
    ax.set_ylabel("Failed requests"); ax.set_title("Contiguous allocation: failed requests")
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)
    return True


def terminal_screenshot(text_path, png_path, title="terminal"):
    """Render a text transcript as a terminal-style PNG (used for evidence)."""
    plt = _plt()
    if not plt:
        return False
    lines = Path(text_path).read_text(encoding="utf-8", errors="replace").splitlines()[:60]
    h = 0.125 * max(len(lines), 6) + 0.8
    fig = plt.figure(figsize=(11, h), facecolor="#1e1e1e")
    fig.text(0.01, 1 - 0.12 / h, f"● ● ●   {title}", color="#aaaaaa", va="top", fontsize=8, family="monospace")
    fig.text(0.01, 1 - 0.5 / h, "\n".join(l[:130] for l in lines), color="#d4d4d4", va="top",
             fontsize=7, family="monospace", linespacing=1.2)
    fig.savefig(png_path, dpi=110, facecolor=fig.get_facecolor()); plt.close(fig)
    return True
