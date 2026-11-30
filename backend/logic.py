from collections import deque


def _build_step_record(step, page, status, frame_index, evicted_page, evicted_frame_index, frames):
    """Records step status (Hit/Fault), holding frame index, evicted page, and memory snapshot."""
    return {
        "step": step,
        "page": page,
        "status": status,                           # "Hit" or "Fault"
        "frame_index": frame_index,                 # Frame slot (0 to capacity-1) holding the page
        "evicted_page": evicted_page,               # Page kicked out, or None
        "evicted_frame_index": evicted_frame_index, # Slot index where eviction happened, or None
        "frames": list(frames),                     # Snapshot of memory frames at this step
    }


def _summarize(algorithm_name, reference_string, capacity, steps):
    """Calculates total hits, faults, and ratios for the simulation."""
    total_requests = len(reference_string)
    hits = sum(1 for s in steps if s["status"] == "Hit")
    faults = total_requests - hits

    return {
        "algorithm": algorithm_name,
        "reference_string": list(reference_string),
        "capacity": capacity,
        "total_requests": total_requests,
        "total_hits": hits,
        "total_faults": faults,
        "hit_ratio": round((hits / total_requests) * 100, 2) if total_requests else 0.0,
        "fault_ratio": round((faults / total_requests) * 100, 2) if total_requests else 0.0,
        "steps": steps,
    }


# 1. FIFO (First-In, First-Out)
def run_fifo(reference_string, capacity):
    frames = [None] * capacity
    arrival_queue = deque()  # Queue tracking insertion order in O(1) time
    steps = []

    for step_num, page in enumerate(reference_string, start=1):
        if page in frames:
            frame_index = frames.index(page)
            steps.append(_build_step_record(step_num, page, "Hit", frame_index, None, None, frames))
        else:
            if None in frames:
                frame_index = frames.index(None)
                evicted_page = None
                evicted_frame_index = None
            else:
                evicted_page = arrival_queue.popleft()  # Remove oldest page
                frame_index = frames.index(evicted_page)
                evicted_frame_index = frame_index

            frames[frame_index] = page
            arrival_queue.append(page)
            steps.append(
                _build_step_record(step_num, page, "Fault", frame_index, evicted_page, evicted_frame_index, frames)
            )

    return _summarize("FIFO", reference_string, capacity, steps)


# 2. LRU (Least Recently Used)
def run_lru(reference_string, capacity):
    frames = [None] * capacity
    last_used = {}  # Maps page -> most recent step index where it was accessed
    steps = []

    for step_num, page in enumerate(reference_string, start=1):
        if page in frames:
            frame_index = frames.index(page)
            last_used[page] = step_num  # Refresh access timestamp
            steps.append(_build_step_record(step_num, page, "Hit", frame_index, None, None, frames))
        else:
            if None in frames:
                frame_index = frames.index(None)
                evicted_page = None
                evicted_frame_index = None
            else:
                # Remove page with the smallest (oldest) last_used timestamp
                evicted_page = min(frames, key=lambda p: last_used[p])
                frame_index = frames.index(evicted_page)
                evicted_frame_index = frame_index
                del last_used[evicted_page]

            frames[frame_index] = page
            last_used[page] = step_num
            steps.append(
                _build_step_record(step_num, page, "Fault", frame_index, evicted_page, evicted_frame_index, frames)
            )

    return _summarize("LRU", reference_string, capacity, steps)


# 3. Optimal (OPT)
def run_optimal(reference_string, capacity):
    frames = [None] * capacity
    steps = []

    for idx, page in enumerate(reference_string):
        step_num = idx + 1

        if page in frames:
            frame_index = frames.index(page)
            steps.append(_build_step_record(step_num, page, "Hit", frame_index, None, None, frames))
        else:
            if None in frames:
                frame_index = frames.index(None)
                evicted_page = None
                evicted_frame_index = None
            else:
                future_requests = reference_string[idx + 1 :]
                farthest_distance = -1
                evicted_page = None

                for candidate in frames:
                    if candidate not in future_requests:
                        next_use = float("inf")  # Never used again
                    else:
                        next_use = future_requests.index(candidate)

                    # Strict '>' breaks ties deterministically by lowest frame index
                    if next_use > farthest_distance:
                        farthest_distance = next_use
                        evicted_page = candidate

                frame_index = frames.index(evicted_page)
                evicted_frame_index = frame_index

            frames[frame_index] = page
            steps.append(
                _build_step_record(step_num, page, "Fault", frame_index, evicted_page, evicted_frame_index, frames)
            )

    return _summarize("Optimal", reference_string, capacity, steps)


if __name__ == "__main__":
    pages = [7, 0, 1, 2, 0, 3, 0, 4]
    frame_count = 3

    for algo_fn in (run_fifo, run_lru, run_optimal):
        result = algo_fn(pages, frame_count)
        print(f"\n=== {result['algorithm']} (Hits: {result['total_hits']}, Faults: {result['total_faults']}) ===")
        for row in result["steps"]:
            print(row)