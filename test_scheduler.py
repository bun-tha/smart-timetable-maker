"""
Automatic checks for the Smart Timetable Maker solvers.

Run with:      python test_scheduler.py
Or via pytest: pytest test_scheduler.py   (if pytest is installed)

Property-based invariant checks, verified for EVERY method
(FCFS and EDF greedy + backtracking) across many random instances:
  * no slot is used twice,
  * no task is placed after its deadline,
  * the daily cap (max_per_day) is never exceeded,
  * the spread rule (per_task_day) is never exceeded,
  * a solver never schedules more hours than a task asked for,
  * every scheduled slot really is a free slot.
"""

import random
import sys

from scheduler import (Task, build_free_slots, clean_tasks, greedy_edf, backtracking)

MAX_PER_DAY = 3
PER_TASK_DAY = 2


def make_instances(n=20, seed=1):
    """Generate `n` random (tasks, free_slots) pairs, reproducibly."""
    rng = random.Random(seed)
    instances = []
    for _ in range(n):
        tasks = [Task(f"Task{i + 1}", rng.randint(2, 5), rng.randint(2, 6)) for i in range(5)]
        windows = {d: (17, 22) for d in range(7)}          # 17:00 -> 22:00 each day
        free = build_free_slots(windows)                    # no busy slots in these tests
        instances.append((tasks, free))
    return instances


def run_all(tasks, free):
    """Run all three solvers and return their results."""
    return [
        greedy_edf(tasks, free, MAX_PER_DAY, PER_TASK_DAY, order="fcfs"),
        greedy_edf(tasks, free, MAX_PER_DAY, PER_TASK_DAY, order="edf"),
        backtracking(tasks, free, MAX_PER_DAY, PER_TASK_DAY),
    ]


def check_invariants(tasks, free, results):
    need = {t.name: t.hours for t in tasks}
    deadline = {t.name: t.deadline for t in tasks}
    for res in results:
        got = {t.name: 0 for t in tasks}
        day_load = {}
        task_day = {}
        for slot, name in res.assignment.items():
            # slot really is free
            assert slot in free, f"{slot} for '{name}' is not a free slot"
            # no task after its deadline
            assert slot[0] <= deadline[name], \
                f"'{name}' placed on day {slot[0]} > deadline {deadline[name]}"
            # daily cap
            day_load[slot[0]] = day_load.get(slot[0], 0) + 1
            assert day_load[slot[0]] <= MAX_PER_DAY, f"daily cap exceeded on day {slot[0]}"
            # spread rule
            task_day[(name, slot[0])] = task_day.get((name, slot[0]), 0) + 1
            assert task_day[(name, slot[0])] <= PER_TASK_DAY, \
                f"'{name}' exceeds {PER_TASK_DAY} hour(s) on one day"
            # never schedule more than requested
            got[name] += 1
            assert got[name] <= need[name], f"'{name}' was over-scheduled"
        # no slot used twice (dict keys must be unique)
        assert len(set(res.assignment)) == len(res.assignment), "a slot is double-booked"


def test_no_slot_used_twice():
    results = [r for tasks, free in make_instances() for r in run_all(tasks, free)]
    assert results, "no results produced"
    for res in results:
        assert len(set(res.assignment)) == len(res.assignment)


def test_no_task_after_deadline():
    for tasks, free in make_instances():
        deadline = {t.name: t.deadline for t in tasks}
        for res in run_all(tasks, free):
            for (d, _), name in res.assignment.items():
                assert d <= deadline[name]


def test_daily_cap_never_exceeded():
    for tasks, free in make_instances():
        for res in run_all(tasks, free):
            load = {}
            for (d, _), _ in res.assignment.items():
                load[d] = load.get(d, 0) + 1
            assert max(load.values(), default=0) <= MAX_PER_DAY


def test_spread_rule_respected():
    for tasks, free in make_instances():
        for res in run_all(tasks, free):
            per = {}
            for (d, _), name in res.assignment.items():
                per[(name, d)] = per.get((name, d), 0) + 1
            assert max(per.values(), default=0) <= PER_TASK_DAY


def test_invariants_across_many_instances():
    for tasks, free in make_instances(n=50):
        check_invariants(tasks, free, run_all(tasks, free))


def test_clean_tasks_handles_bad_input():
    raw = [
        Task("A", 2, 4),     # valid, survives
        Task("", 3, 3),      # empty name  -> dropped
        Task("B", 0, 3),     # 0 hours     -> dropped
        Task(" C ", 2, 99),  # bad deadline-> dropped (name would be stripped)
        Task("B", 4, 5),
        Task("B", 2, 2),     # duplicate of B -> renamed, hours NOT mixed
    ]
    cleaned, issues = clean_tasks(raw)
    names = [t.name for t in cleaned]
    assert "A" in names and "B" in names and "B (2)" in names
    assert all(t.hours > 0 and 0 <= t.deadline <= 6 for t in cleaned)
    assert any("empty name" in m for m in issues)
    assert any("0" in m and "hours" in m for m in issues)
    assert any("Duplicate" in m for m in issues)


def _main():
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_") and callable(v)]
    passed = 0
    for fn in tests:
        try:
            fn()
            print(f"  PASS  {fn.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"  FAIL  {fn.__name__}: {e}")
    print(f"\n{passed}/{len(tests)} tests passed.")
    sys.exit(0 if passed == len(tests) else 1)


if __name__ == "__main__":
    _main()