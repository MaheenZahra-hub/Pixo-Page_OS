from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from logic import run_fifo, run_lru, run_optimal
from comparison import (
    compare_algorithms,
    belady_demo,
    thrashing_single_process,
    thrashing_multiprogramming,
    THRASHING_EXPLANATION,
)

app = FastAPI(title="Pixo-Page OS Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class SimRequest(BaseModel):
    pages: list[int]
    frameCount: int
    algorithm: str = "FIFO"


class ThrashRequest(BaseModel):
    allocatedFrames: int = 2
    workingSetSize: int = 5
    maxFrames: int = 10
    totalFrames: int = 30
    maxProcesses: int = 12


def _to_ui_simulation(py_res: dict, algo_label: str) -> dict:
    steps = []
    for s in py_res["steps"]:
        is_hit = s["status"] == "Hit"
        evicted = s["evicted_page"]
        target_idx = s["frame_index"]
        clean_frames = [f for f in s["frames"] if f is not None]

        if is_hit:
            reason = (
                f"HIT: Page {s['page']} is already loaded in Slot {target_idx}."
            )
        elif evicted is None:
            reason = (
                f"FAULT: Free memory available. Loaded Page {s['page']} into "
                f"empty Slot {target_idx}."
            )
        else:
            reason = (
                f"FAULT ({algo_label}): Memory full. Evicted Page {evicted} "
                f"from Slot {s['evicted_frame_index']} and loaded Page {s['page']}."
            )

        steps.append({
            "stepNumber": s["step"],
            "page": s["page"],
            "frames": clean_frames,
            "isHit": is_hit,
            "evicted": evicted,
            "targetIndex": target_idx,
            "reason": reason,
        })

    return {
        "steps": steps,
        "hits": py_res["total_hits"],
        "faults": py_res["total_faults"],
        "total": py_res["total_requests"],
    }


@app.post("/api/simulate")
def simulate_api(req: SimRequest):
    if not req.pages:
        return {"steps": [], "hits": 0, "faults": 0, "total": 0}

    algo = req.algorithm.upper()
    if algo == "LRU":
        raw = run_lru(req.pages, req.frameCount)
    elif algo == "OPTIMAL":
        raw = run_optimal(req.pages, req.frameCount)
    else:
        raw = run_fifo(req.pages, req.frameCount)

    return _to_ui_simulation(raw, algo)


@app.post("/api/compare")
def compare_api(req: SimRequest):
    fifo = _to_ui_simulation(run_fifo(req.pages, req.frameCount), "FIFO")
    lru = _to_ui_simulation(run_lru(req.pages, req.frameCount), "LRU")
    optimal = _to_ui_simulation(run_optimal(req.pages, req.frameCount), "OPTIMAL")

    low_f = max(1, req.frameCount - 1)
    belady = belady_demo(
        reference_string=req.pages,
        low_frames=low_f,
        high_frames=req.frameCount,
        max_frames=max(7, req.frameCount + 2),
    )
    summary = compare_algorithms(req.pages, req.frameCount)

    return {
        "FIFO": fifo,
        "LRU": lru,
        "OPTIMAL": optimal,
        "belady": belady,
        "summary": summary,
    }


@app.post("/api/thrashing")
def thrashing_api(req: ThrashRequest):
    single = thrashing_single_process(
        working_set_size=req.workingSetSize,
        max_frames=req.maxFrames,
    )
    multi = thrashing_multiprogramming(
        total_frames=req.totalFrames,
        working_set_size=req.workingSetSize,
        max_processes=req.maxProcesses,
    )

    matched = next(
        (p for p in single["points"] if p["frames"] == req.allocatedFrames),
        single["points"][0],
    )
    cpu_pct = round(matched["cpu_useful_pct"])
    io_pct = 100 - cpu_pct

    return {
        "singleProcess": single,
        "multiprogramming": multi,
        "explanation": THRASHING_EXPLANATION,
        "gauge": {
            "allocatedFrames": req.allocatedFrames,
            "cpuTime": cpu_pct,
            "ioTime": io_pct,
            "isThrashing": matched["thrashing"],
            "faultRatio": matched["fault_ratio"],
        },
    }