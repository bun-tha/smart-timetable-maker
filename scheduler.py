"""
scheduler.py - the AI part of the Smart Timetable Maker.

Problem (a Constraint Satisfaction Problem, CSP):
  * Each task needs some number of 1-hour study blocks.
  * Each task has a deadline day (0 = Mon ... 6 = Sun). Blocks must be on or before it.
  * Each block must go into a FREE slot (day, hour). Busy slots are not allowed.
  * One block per slot.
  * Daily cap: at most `max_per_day` study hours in one day.
  * Spread rule: at most `per_task_day` hours of the SAME task on one day.

Two solvers are compared:
  1. greedy_edf      - Earliest Deadline First, takes the first valid slot. Fast, never undoes a choice.
  2. backtracking    - Depth-first search that DOES undo choices when it hits a dead end.
"""

import random
import time
from collections import Counter
from dataclasses import dataclass

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


@dataclass
class Task:
    name: str
    hours: int      # number of 1-hour blocks needed
    deadline: int   # last allowed day index (0-6)


@dataclass
class Result:
    method: str
    assignment: dict      # {(day, hour): task_name}
    scheduled: int        # blocks placed
    total: int            # blocks needed
    seconds: float
    nodes: int            # search steps (for backtracking; for greedy = blocks tried)
    timed_out: bool = False

    @property
    def success(self):
        return self.scheduled == self.total


# ---------------------------------------------------------------- helpers
def valid_slots(task, free_slots, assignment, max_per_day, per_task_day):
    """Free slots where one more block of `task` can legally go."""
    out = []
    day_load = {}
    task_day = {}
    for (d, h), name in assignment.items():
        day_load[d] = day_load.get(d, 0) + 1
        if name == task.name:
            task_day[d] = task_day.get(d, 0) + 1
    for (d, h) in free_slots:
        if (d, h) in assignment:
            continue
        if d > task.deadline:
            continue
        if day_load.get(d, 0) >= max_per_day:
            continue
        if task_day.get(d, 0) >= per_task_day:
            continue
        out.append((d, h))
    return out


# ---------------------------------------------------------------- input cleaning
def clean_tasks(tasks):
    """
    Validate raw tasks before scheduling.
    - Drops rows with an empty name, 0 (or blank) hours, or an invalid deadline.
    - Renames duplicates so their hours are NEVER mixed (a real bug risk).
    Returns (cleaned_tasks, issues) where each issue is a human-readable warning.
    """
    issues = []
    cleaned = []
    for t in tasks:
        name = (getattr(t, "name", "") or "").strip()
        hours = int(getattr(t, "hours", 0) or 0)
        deadline = int(getattr(t, "deadline", -1))
        if not name:
            issues.append("A task with an empty name was skipped.")
            continue
        if hours <= 0:
            issues.append(f"'{name}' has 0 (or blank) hours and was skipped.")
            continue
        if not (0 <= deadline <= 6):
            issues.append(f"'{name}' has a missing/invalid deadline and was skipped.")
            continue
        cleaned.append(Task(name, hours, deadline))

    seen = Counter()
    final = []
    for t in cleaned:
        seen[t.name] += 1
        if seen[t.name] == 1:
            final.append(t)
        else:
            new_name = f"{t.name} ({seen[t.name]})"
            issues.append(f"Duplicate name '{t.name}' was renamed to '{new_name}' "
                          f"so their hours aren't mixed.")
            final.append(Task(new_name, t.hours, t.deadline))
    return final, issues


# ---------------------------------------------------------------- solver 1: greedy
def greedy_edf(tasks, free_slots, max_per_day=4, per_task_day=2, order="edf"):
    """
    Greedy: picks the earliest valid slot for each block. Never backtracks.
    order="edf"  -> Earliest Deadline First (smart ordering)
    order="fcfs" -> First Come First Served, tasks in the order typed in (naive ordering)
    """
    start = time.perf_counter()
    free_slots = sorted(free_slots)
    assignment = {}
    tried = 0
    ordered = sorted(tasks, key=lambda t: (t.deadline, -t.hours)) if order == "edf" else list(tasks)
    label = "Greedy (EDF)" if order == "edf" else "Greedy (FCFS, naive)"
    for task in ordered:
        for _ in range(task.hours):
            tried += 1
            options = valid_slots(task, free_slots, assignment, max_per_day, per_task_day)
            if options:
                assignment[options[0]] = task.name
    total = sum(t.hours for t in tasks)
    return Result(label, assignment, len(assignment), total,
                  time.perf_counter() - start, tried)


# ---------------------------------------------------------------- solver 2: backtracking
def backtracking(tasks, free_slots, max_per_day=4, per_task_day=2, node_limit=200_000):
    """
    Depth-first search with backtracking.
    Variables: each study block. Domain: valid slots.
    Heuristics: blocks ordered by deadline (most urgent first); within a task, slots are tried
    in increasing order so identical blocks are not tried in every permutation (symmetry breaking).
    Stops after `node_limit` steps and reports the best partial schedule it found.
    """
    start = time.perf_counter()
    free_slots = sorted(free_slots)
    blocks = []
    for t in sorted(tasks, key=lambda t: (t.deadline, -t.hours)):
        for k in range(t.hours):
            blocks.append((t, k))
    total = len(blocks)

    assignment = {}
    g = greedy_edf(tasks, free_slots, max_per_day, per_task_day)
    best = {"assign": dict(g.assignment), "count": g.scheduled}  # fallback = greedy result
    nodes = 0
    timed_out = False
    last_slot = {}  # task name -> last slot index used (for symmetry breaking)

    def solve(i):
        nonlocal nodes, timed_out
        if len(assignment) > best["count"]:
            best["assign"], best["count"] = dict(assignment), len(assignment)
        if i == total:
            return True
        task, k = blocks[i]
        nodes += 1
        if nodes > node_limit:
            timed_out = True
            return False
        options = valid_slots(task, free_slots, assignment, max_per_day, per_task_day)
        lo = last_slot.get(task.name, -1)
        for slot in options:
            idx = free_slots.index(slot)
            if idx <= lo:
                continue
            assignment[slot] = task.name
            prev = last_slot.get(task.name)
            last_slot[task.name] = idx
            if solve(i + 1):
                return True
            # undo choice -> this is the "backtrack"
            del assignment[slot]
            if prev is None:
                del last_slot[task.name]
            else:
                last_slot[task.name] = prev
            if timed_out:
                return False
        return False

    solved = solve(0)
    final = dict(assignment) if solved else best["assign"]
    return Result("Backtracking", final, len(final), total,
                  time.perf_counter() - start, nodes, timed_out)


# ---------------------------------------------------------------- slot builder
def build_free_slots(windows, busy=()):
    """windows = {day: (start_hour, end_hour)}; busy = set of (day, hour) blocked slots."""
    slots = []
    for d, (s, e) in windows.items():
        for h in range(s, e):
            if (d, h) not in busy:
                slots.append((d, h))
    return slots


# ---------------------------------------------------------------- experiments
def random_instance(rng, n_tasks=6):
    tasks = [Task(f"Task{i+1}", rng.randint(1, 4), rng.randint(1, 6)) for i in range(n_tasks)]
    windows = {d: (17, 22) for d in range(7)}  # 5 free hours per day, 17:00-22:00
    busy = {(d, h) for d in range(7) for h in range(17, 22) if rng.random() < 0.35}
    return tasks, build_free_slots(windows, busy)


def run_experiment(n_instances=200, n_tasks=5, seed=1, max_per_day=3, per_task_day=2):
    """Compare the two solvers on random timetables. Tight limits make the problem harder."""
    rng = random.Random(seed)
    stats = {"Greedy (FCFS, naive)": [0, 0.0, 0], "Greedy (EDF)": [0, 0.0, 0],
             "Backtracking": [0, 0.0, 0]}  # solved, time, hours scheduled
    total_hours = 0
    for _ in range(n_instances):
        tasks, slots = random_instance(rng, n_tasks)
        total_hours += sum(t.hours for t in tasks)
        f = greedy_edf(tasks, slots, max_per_day, per_task_day, order="fcfs")
        g = greedy_edf(tasks, slots, max_per_day, per_task_day, order="edf")
        b = backtracking(tasks, slots, max_per_day, per_task_day, node_limit=50_000)
        for r in (f, g, b):
            stats[r.method][0] += int(r.success)
            stats[r.method][1] += r.seconds
            stats[r.method][2] += r.scheduled
    rows = []
    for method, (solved, secs, hrs) in stats.items():
        rows.append({
            "Method": method,
            "Fully solved (%)": round(100 * solved / n_instances, 1),
            "Hours scheduled (%)": round(100 * hrs / total_hours, 1),
            "Avg time (ms)": round(1000 * secs / n_instances, 2),
        })
    return rows


if __name__ == "__main__":
    for row in run_experiment():
        print(row)
