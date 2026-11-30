"""
Member 3 - Comparison & Thrashing Lead
======================================
Builds on Member 1's logic (run_fifo, run_lru, run_optimal).

Three features:
  1. compare_algorithms()  -> side-by-side table / bar chart on the SAME string
  2. belady_demo()         -> Belady's Anomaly preset (FIFO: 3 frames=9, 4 frames=10)
  3. thrashing_demo()      -> proves CPU spends 90%+ of its time waiting on swaps

Every function RETURNS plain dicts/lists (for Member 2's UI to display) and
has a matching plot_*() function that draws a matplotlib chart.
"""
import random

from logic import run_fifo, run_lru, run_optimal   # Member 1's file (rename if needed)

ALGORITHMS = {"FIFO": run_fifo, "LRU": run_lru, "Optimal": run_optimal}


# ----------------------------------------------------------------------
# 1. COMPARISON SUMMARY
# ----------------------------------------------------------------------
def compare_algorithms(reference_string, capacity):
    """Run all three algorithms on the exact same input and collect the totals."""
    rows = []
    for name, fn in ALGORITHMS.items():
        r = fn(reference_string, capacity)
        rows.append({
            "algorithm": name,
            "total_requests": r["total_requests"],
            "total_hits": r["total_hits"],
            "total_faults": r["total_faults"],
            "hit_ratio": r["hit_ratio"],
            "fault_ratio": r["fault_ratio"],
        })
    best = min(row["total_faults"] for row in rows)
    for row in rows:
        row["is_best"] = row["total_faults"] == best
    return {"reference_string": list(reference_string), "capacity": capacity, "rows": rows}


def format_comparison_table(comparison):
    """Plain-text table (useful for console / report screenshots)."""
    lines = [
        f"Reference string: {comparison['reference_string']}   Frames: {comparison['capacity']}",
        f"{'Algorithm':<10}{'Hits':>6}{'Faults':>8}{'Fault %':>10}{'Hit %':>9}",
        "-" * 43,
    ]
    for r in comparison["rows"]:
        star = "  <- best" if r["is_best"] else ""
        lines.append(f"{r['algorithm']:<10}{r['total_hits']:>6}{r['total_faults']:>8}"
                     f"{r['fault_ratio']:>9.2f}%{r['hit_ratio']:>8.2f}%{star}")
    return "\n".join(lines)


def plot_comparison(comparison, save_path=None):
    import matplotlib.pyplot as plt
    rows = comparison["rows"]
    names = [r["algorithm"] for r in rows]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

    x = range(len(names))
    w = 0.38
    b1 = ax1.bar([i - w / 2 for i in x], [r["total_hits"] for r in rows], w, label="Hits", color="#2e9e4f")
    b2 = ax1.bar([i + w / 2 for i in x], [r["total_faults"] for r in rows], w, label="Faults", color="#d64545")
    ax1.set_xticks(list(x)); ax1.set_xticklabels(names)
    ax1.set_title("Total Hits vs Faults"); ax1.set_ylabel("Count"); ax1.legend()
    for b in list(b1) + list(b2):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height(), int(b.get_height()),
                 ha="center", va="bottom", fontsize=9)

    bars = ax2.bar(names, [r["fault_ratio"] for r in rows], color="#d64545")
    ax2.set_title("Fault Ratio (%)"); ax2.set_ylabel("%"); ax2.set_ylim(0, 105)
    for b in bars:
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{b.get_height():.1f}%",
                 ha="center", va="bottom", fontsize=9)

    fig.suptitle(f"FIFO vs LRU vs Optimal  |  {comparison['capacity']} frames, "
                 f"{len(comparison['reference_string'])} requests")
    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150)
    return fig


# ----------------------------------------------------------------------
# 2. BELADY'S ANOMALY PRESET
# ----------------------------------------------------------------------
BELADY_STRING = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]


def belady_demo(reference_string=None, low_frames=3, high_frames=4, max_frames=7):
    """
    Shows that under FIFO more frames can mean MORE faults.
    Returns the 3-vs-4 frame comparison for all algorithms plus a frame sweep.
    """
    ref = list(reference_string) if reference_string is not None else list(BELADY_STRING)

    focus = {}
    for name, fn in ALGORITHMS.items():
        focus[name] = {
            low_frames: fn(ref, low_frames)["total_faults"],
            high_frames: fn(ref, high_frames)["total_faults"],
        }

    sweep = {name: [fn(ref, f)["total_faults"] for f in range(1, max_frames + 1)]
             for name, fn in ALGORITHMS.items()}

    anomaly = {name: any(sweep[name][i + 1] > sweep[name][i] for i in range(max_frames - 1))
               for name in ALGORITHMS}

    fifo_low, fifo_high = focus["FIFO"][low_frames], focus["FIFO"][high_frames]
    return {
        "reference_string": ref,
        "low_frames": low_frames,
        "high_frames": high_frames,
        "focus_faults": focus,
        "sweep_frames": list(range(1, max_frames + 1)),
        "sweep_faults": sweep,
        "anomaly_detected": anomaly,
        "fifo_anomaly_occurs": fifo_high > fifo_low,
        "explanation": (
            f"FIFO with {low_frames} frames = {fifo_low} faults, but with {high_frames} frames = "
            f"{fifo_high} faults. More memory made FIFO WORSE (Belady's Anomaly). "
            "FIFO ignores how recently a page was used, so a bigger memory can change eviction "
            "order and throw out pages that are about to be needed. LRU and Optimal are 'stack "
            "algorithms': the pages held with k frames are always a subset of those held with "
            "k+1 frames, so they can never show this anomaly."
        ),
    }


def plot_belady(demo, save_path=None):
    import matplotlib.pyplot as plt
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

    lo, hi = demo["low_frames"], demo["high_frames"]
    f = demo["focus_faults"]["FIFO"]
    bars = ax1.bar([f"{lo} frames", f"{hi} frames"], [f[lo], f[hi]], color=["#3b7dd8", "#d64545"])
    ax1.set_title("FIFO: more frames, MORE faults"); ax1.set_ylabel("Page faults")
    ax1.set_ylim(0, max(f[lo], f[hi]) + 2)
    for b in bars:
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height(), int(b.get_height()),
                 ha="center", va="bottom", fontsize=11, fontweight="bold")

    colors = {"FIFO": "#d64545", "LRU": "#3b7dd8", "Optimal": "#2e9e4f"}
    for name, ys in demo["sweep_faults"].items():
        ax2.plot(demo["sweep_frames"], ys, marker="o", label=name, color=colors[name])
    ax2.set_title("Faults vs number of frames"); ax2.set_xlabel("Frames"); ax2.set_ylabel("Faults")
    ax2.legend(); ax2.grid(alpha=0.3)
    fig.suptitle("Belady's Anomaly  |  string: " + " ".join(map(str, demo["reference_string"])))
    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150)
    return fig


# ----------------------------------------------------------------------
# 3. THRASHING DEMO
# ----------------------------------------------------------------------
# Time model (in units of ONE memory access):
#   page hit   costs 1 unit  (useful CPU work)
#   page fault costs 1 + FAULT_COST units (the extra FAULT_COST = waiting for disk swap)
# Real hardware: ~100 ns RAM vs ~ms disk, i.e. 10,000x+ slower. We use a
# conservative 1000x so the demo is not exaggerated.
FAULT_COST = 1000


def generate_locality_string(working_set_size=5, phases=16, refs_per_phase=1250,
                             page_universe=200, seed=42):
    """
    Program with locality of reference: in each phase it uses a small 'working set'
    of pages repeatedly, then moves on to a new set. This is how real programs behave.
    """
    rng = random.Random(seed)
    ref = []
    for _ in range(phases):
        ws = rng.sample(range(page_universe), working_set_size)
        ref.extend(rng.choice(ws) for _ in range(refs_per_phase))
    return ref


def time_breakdown(result, fault_cost=FAULT_COST):
    """Split total time into useful work vs time waiting for page swaps."""
    useful = result["total_requests"]                 # 1 unit per reference
    waiting = result["total_faults"] * fault_cost     # disk wait per fault
    total = useful + waiting
    return {
        "useful_time": useful,
        "waiting_time": waiting,
        "cpu_useful_pct": round(useful / total * 100, 2),
        "waiting_pct": round(waiting / total * 100, 2),
    }


def thrashing_single_process(working_set_size=5, max_frames=10, fault_cost=FAULT_COST, seed=42):
    """
    DEMO A: one program, vary the frames it is given (using LRU).
    Below its working-set size the fault rate explodes and waiting time -> 90%+.
    """
    ref = generate_locality_string(working_set_size=working_set_size, seed=seed)
    points = []
    for frames in range(1, max_frames + 1):
        r = run_lru(ref, frames)
        tb = time_breakdown(r, fault_cost)
        points.append({"frames": frames, "faults": r["total_faults"],
                       "fault_ratio": r["fault_ratio"], **tb,
                       "thrashing": tb["waiting_pct"] >= 90})
    return {"working_set_size": working_set_size, "reference_length": len(ref),
            "fault_cost": fault_cost, "points": points}


def thrashing_multiprogramming(total_frames=30, working_set_size=5, max_processes=12,
                               fault_cost=FAULT_COST, seed=42):
    """
    DEMO B (the classic textbook graph): CPU utilisation vs degree of multiprogramming.
    Total RAM is fixed. More processes -> each gets fewer frames (total_frames // N).
    Once that drops below the working-set size, every process faults constantly,
    all of them sit waiting on the swap disk, and CPU utilisation COLLAPSES.

    Model: one process alone is busy a fraction b of the time (useful / total).
    With N processes overlapping, CPU utilisation ~ min(100%, N * b).
    """
    ref = generate_locality_string(working_set_size=working_set_size, seed=seed)
    points = []
    for n in range(1, max_processes + 1):
        frames_each = total_frames // n
        if frames_each < 1:
            break
        r = run_lru(ref, frames_each)
        tb = time_breakdown(r, fault_cost)
        busy = tb["cpu_useful_pct"] / 100
        util = min(1.0, n * busy) * 100
        points.append({"processes": n, "frames_each": frames_each,
                       "fault_ratio": r["fault_ratio"],
                       "cpu_utilisation_pct": round(util, 2),
                       "waiting_pct": round(100 - util, 2),
                       "thrashing": frames_each < working_set_size})
    return {"total_frames": total_frames, "working_set_size": working_set_size,
            "fault_cost": fault_cost, "points": points}


def plot_thrashing(single, multi, save_path=None):
    import matplotlib.pyplot as plt
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.6))

    # A: waiting % vs frames
    xs = [p["frames"] for p in single["points"]]
    wait = [p["waiting_pct"] for p in single["points"]]
    ax1.plot(xs, wait, marker="o", color="#d64545", label="% time waiting for swaps")
    ax1.plot(xs, [100 - w for w in wait], marker="o", color="#2e9e4f", label="% time doing real work")
    ax1.axhline(90, ls="--", color="gray", lw=1)
    ax1.text(xs[-1], 91, "90% line", ha="right", fontsize=8, color="gray")
    ax1.axvline(single["working_set_size"], ls=":", color="#3b7dd8")
    ax1.text(single["working_set_size"] + 0.1, 50, "working set size", rotation=90, color="#3b7dd8", fontsize=8)
    ax1.axvspan(0.5, single["working_set_size"] - 0.5, color="#d64545", alpha=0.08)
    ax1.set_xlabel("Frames given to the program"); ax1.set_ylabel("% of total time")
    ax1.set_title("A) Too few frames -> program just waits"); ax1.set_ylim(0, 105)
    ax1.legend(loc="center right", fontsize=8); ax1.grid(alpha=0.3)

    # B: CPU utilisation vs processes
    ns = [p["processes"] for p in multi["points"]]
    util = [p["cpu_utilisation_pct"] for p in multi["points"]]
    ax2.plot(ns, util, marker="o", color="#3b7dd8")
    first_thrash = next((p["processes"] for p in multi["points"] if p["thrashing"]), None)
    if first_thrash:
        ax2.axvspan(first_thrash - 0.5, ns[-1] + 0.5, color="#d64545", alpha=0.1)
        ax2.text(first_thrash, 50, "THRASHING", color="#d64545", fontweight="bold")
    ax2.set_xlabel("Degree of multiprogramming (number of processes)")
    ax2.set_ylabel("CPU utilisation (%)"); ax2.set_ylim(0, 105)
    ax2.set_title(f"B) Fixed RAM ({multi['total_frames']} frames) shared by more processes")
    ax2.grid(alpha=0.3)

    fig.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150)
    return fig


THRASHING_EXPLANATION = (
    "Thrashing happens when a process does not have enough frames to hold its working set "
    "(the pages it is actively using). It faults on almost every reference, each fault needs a "
    "slow disk swap, and the page it just loaded evicts another page it needs a moment later. "
    "The CPU sits idle waiting on I/O, the OS sees low CPU use and admits MORE processes, which "
    "shrinks everyone's share of RAM further - a vicious cycle. Fix: give each process at least "
    "its working set (working-set model), use page-fault-frequency control, or reduce the degree "
    "of multiprogramming."
)


# ----------------------------------------------------------------------
if __name__ == "__main__":
    # 1. Comparison on the standard string
    cmp_ = compare_algorithms([7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2], 3)
    print(format_comparison_table(cmp_)); print()
    plot_comparison(cmp_, "comparison_chart.png")

    # 2. Belady
    demo = belady_demo()
    print(demo["explanation"]); print(demo["focus_faults"]); print(demo["anomaly_detected"]); print()
    plot_belady(demo, "belady_chart.png")

    # 3. Thrashing
    single = thrashing_single_process()
    multi = thrashing_multiprogramming()
    for p in single["points"]:
        print(p["frames"], p["fault_ratio"], p["waiting_pct"], p["thrashing"])
    print()
    for p in multi["points"]:
        print(p["processes"], p["frames_each"], p["cpu_utilisation_pct"], p["thrashing"])
    plot_thrashing(single, multi, "thrashing_chart.png")
