"""
app.py - interface for the Smart Timetable Maker.
Run with:  streamlit run app.py
"""

import pandas as pd
import streamlit as st

from scheduler import (DAY_NAMES, Task, backtracking, build_free_slots,
                       clean_tasks, greedy_edf, run_experiment)

# Color palette used to colour each task in the timetable grid.
PALETTE = ["#4F46E5", "#0EA5E9", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6",
           "#EC4899", "#14B8A6", "#F97316", "#84CC16"]

st.set_page_config(page_title="Smart Timetable Maker 📅", page_icon="🧠",
                   layout="wide", initial_sidebar_state="expanded")

# ------------------------------------------------------------------ look & feel
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap');
:root{--brand:#4F46E5;--ink:#1E293B;--muted:#64748B;--bg:#F8FAFC;--card:#fff;--line:#E2E8F0}
.stApp{font-family:'Inter',sans-serif}
[data-testid="stAppViewContainer"]{background:linear-gradient(180deg,#EEF2FF 0%,var(--bg) 280px)}
[data-testid="stHeader"]{background:transparent}
.block-container{padding-top:0.9rem;padding-bottom:3rem}
footer{visibility:hidden}
[data-testid="stToolbar"]{visibility:hidden}
.hero .badge{display:inline-block;background:#EEF2FF;color:#4338CA;font-size:.72rem;font-weight:700;letter-spacing:1.1px;padding:.34rem .8rem;border-radius:999px;margin-bottom:.9rem}
.hero h1{font-size:1.95rem;font-weight:800;letter-spacing:-.5px;margin:0;color:var(--ink)}
.hero .sub{color:var(--muted);font-size:1.02rem;margin-top:.25rem;max-width:56rem}
[data-testid="stMetric"]{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:.85rem 1rem;box-shadow:0 1px 2px rgba(15,23,42,.05)}
[data-testid="stMetricLabel"]{color:var(--muted);font-size:.82rem}
[data-testid="stMetricValue"]{color:var(--ink);font-weight:800;font-size:1.65rem}
.stButton>button[kind="primary"]{background:var(--brand);border:none;border-radius:10px;font-weight:700;padding:.55rem 1.2rem}
.stButton>button[kind="primary"]:hover{background:#4338CA}
[data-testid="stTabs"] [data-baseweb="tab"]{font-weight:600}
.chip{display:inline-block;background:var(--brand);color:#fff;width:1.45rem;height:1.45rem;text-align:center;line-height:1.45rem;border-radius:50%;font-weight:800;font-size:.9rem;margin-right:.5rem;vertical-align:middle}
.section{font-size:1.4rem;font-weight:800;letter-spacing:-.3px;color:var(--ink);margin:.4rem 0}
.legend{display:flex;flex-wrap:wrap;gap:.55rem;align-items:center;margin-top:.4rem}
.legend .item{display:inline-flex;align-items:center;gap:.4rem;font-size:.85rem;color:var(--ink)}
.legend .dot{width:.8rem;height:.8rem;border-radius:4px;display:inline-block}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <div class="badge">ICT 309 · FUNDAMENTALS OF AI</div>
  <h1>📅 Smart Timetable Maker</h1>
  <div class="sub">Plan a realistic week for <b>students juggling several deadlines in exam week</b> —
  and see <b>exactly which tasks don't fit, and by how many hours</b>, before it's too late.
  Under the hood it compares <b>greedy search</b> and <b>backtracking</b> — two classic
  <i>constraint‑satisfaction</i> techniques — side by side.</div>
</div>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------ sidebar: rules
with st.sidebar:
    st.markdown('<div class="section" style="font-size:1.15rem">⚙️ Rules</div>', unsafe_allow_html=True)
    max_per_day = st.slider("Max study hours per day", 1, 8, 3)
    per_task_day = st.slider("Max hours of ONE task per day", 1, 4, 2)
    st.header("Free hours")
    start_h, end_h = st.slider("Free window each day (24h clock)", 6, 23, (17, 22))
    days_off = st.multiselect("Days with NO study time", DAY_NAMES, default=[])
    st.header("Busy slots (conflicts)")
    all_slots = [f"{DAY_NAMES[d]} {h:02d}:00" for d in range(7) for h in range(start_h, end_h)]
    busy_labels = st.multiselect("Block specific hours (class, work, family...)", all_slots)

# ------------------------------------------------------------------ tasks
st.markdown('<div class="section"><span class="chip">1</span>Your tasks</div>', unsafe_allow_html=True)
st.write("Each task needs some 1-hour study blocks and must finish by its deadline day.")
default_tasks = pd.DataFrame({
    "Task": ["Math homework", "Physics report", "Essay draft", "Exam revision"],
    "Hours needed": [3, 4, 2, 4],
    "Deadline": ["Wed", "Fri", "Thu", "Sun"],
})
edited = st.data_editor(
    default_tasks, num_rows="dynamic", width="stretch",
    column_config={
        "Hours needed": st.column_config.NumberColumn(min_value=1, max_value=10, step=1),
        "Deadline": st.column_config.SelectboxColumn(options=DAY_NAMES),
    },
)

raw_tasks = []
for _, row in edited.iterrows():
    name = str(row.get("Task", "")).strip()
    try:
        hours = int(float(row.get("Hours needed")))
    except (TypeError, ValueError):
        hours = 0
    dl = str(row.get("Deadline", "")).strip()
    deadline = DAY_NAMES.index(dl) if dl in DAY_NAMES else -1
    raw_tasks.append(Task(name, hours, deadline))

tasks, task_issues = clean_tasks(raw_tasks)
for msg in task_issues:
    st.warning("⚠️ " + msg)
if not tasks:
    st.warning("No valid tasks yet — add at least one task with a name, 1+ hour and a deadline.")

windows = {d: (start_h, end_h) for d in range(7) if DAY_NAMES[d] not in days_off}
busy = {(DAY_NAMES.index(l.split()[0]), int(l.split()[1][:2])) for l in busy_labels}
free_slots = build_free_slots(windows, busy)

c1, c2, c3 = st.columns(3)
c1.metric("Hours needed", sum(t.hours for t in tasks))
c2.metric("Free slots available", len(free_slots))
c3.metric("Blocked slots", len(busy))


def grid(result):
    """Weekly timetable grid: each task is colour-coded, busy/off days shaded."""
    hours = list(range(start_h, end_h))
    df = pd.DataFrame("", index=[f"{h:02d}:00" for h in hours], columns=DAY_NAMES)
    for (d, h), name in result.assignment.items():
        df.loc[f"{h:02d}:00", DAY_NAMES[d]] = name
    for (d, h) in busy:
        df.loc[f"{h:02d}:00", DAY_NAMES[d]] = "⛔ busy"
    for d in range(7):
        if DAY_NAMES[d] in days_off:
            df[DAY_NAMES[d]] = "—"
    colours = task_colours(tasks)

    def colour(v):
        if v == "":
            return "text-align:center"
        if v == "⛔ busy":
            return "background-color:#CBD5E1;color:#475569;text-align:center;font-weight:600"
        if v == "—":
            return "background-color:#E8EDF3;color:#94A3B8;text-align:center"
        c = colours.get(v, "#CBD5E1")
        return f"background-color:{c};color:#fff;font-weight:700;text-align:center"

    return df.style.map(colour).set_properties(**{"text-align": "center"})


def task_colours(tasks):
    """Map each task name to a stable colour from the palette."""
    unique = list(dict.fromkeys(t.name for t in tasks))
    return {n: PALETTE[i % len(PALETTE)] for i, n in enumerate(unique)}


def legend(tasks):
    """HTML legend colour chip per task, plus busy/off keys."""
    items = "".join(
        f'<span class="item"><span class="dot" style="background:{c}"></span>{name}</span>'
        for name, c in task_colours(tasks).items()
    )
    items += '<span class="item"><span class="dot" style="background:#CBD5E1"></span>busy</span>'
    items += '<span class="item"><span class="dot" style="background:#E8EDF3"></span>off</span>'
    return f'<div class="legend">{items}</div>'


tab_make, tab_exp, tab_how = st.tabs(["2. Make my timetable", "3. Experiments", "How it works"])

# ------------------------------------------------------------------ tab: make timetable
with tab_make:
    method = st.radio("Method", ["Backtracking", "Greedy (EDF)", "Greedy (FCFS, naive)"], horizontal=True)
    if st.button("Generate timetable", type="primary"):
        if not tasks:
            st.warning("Add at least one task.")
        else:
            if method == "Backtracking":
                res = backtracking(tasks, free_slots, max_per_day, per_task_day)
            elif method == "Greedy (EDF)":
                res = greedy_edf(tasks, free_slots, max_per_day, per_task_day, order="edf")
            else:
                res = greedy_edf(tasks, free_slots, max_per_day, per_task_day, order="fcfs")
            st.session_state["result"] = res

    res = st.session_state.get("result")
    if res:
        if res.success:
            st.success(f"{res.method}: all {res.total} hours scheduled with no conflicts.")
        else:
            st.error(f"{res.method}: only {res.scheduled} of {res.total} hours could be scheduled.")
            if res.timed_out:
                st.info("Search stopped at its step limit.")
        m1, m2, m3 = st.columns(3)
        m1.metric("Scheduled", f"{res.scheduled}/{res.total}")
        m2.metric("Search steps", res.nodes)
        m3.metric("Time", f"{res.seconds * 1000:.2f} ms")
        st.markdown(legend(tasks), unsafe_allow_html=True)
        st.dataframe(grid(res), width="stretch")
        st.download_button(
            "⬇ Download timetable (CSV)",
            grid(res).data.to_csv(index_label="Hour").encode(),
            file_name="timetable.csv",
            mime="text/csv",
        )

        missing = []
        for t in tasks:
            got = sum(1 for n in res.assignment.values() if n == t.name)
            if got < t.hours:
                missing.append(f"{t.name}: {t.hours - got}h missing")
        if missing:
            st.warning("Not fully scheduled -> " + "; ".join(missing))

    st.divider()
    if st.button("Compare all three methods on these tasks"):
        rows = []
        for label, fn in [
            ("Greedy (FCFS, naive)", lambda: greedy_edf(tasks, free_slots, max_per_day, per_task_day, "fcfs")),
            ("Greedy (EDF)", lambda: greedy_edf(tasks, free_slots, max_per_day, per_task_day, "edf")),
            ("Backtracking", lambda: backtracking(tasks, free_slots, max_per_day, per_task_day)),
        ]:
            r = fn()
            rows.append({"Method": label, "Scheduled": f"{r.scheduled}/{r.total}",
                         "All done?": "Yes" if r.success else "No",
                         "Steps": r.nodes, "Time (ms)": round(r.seconds * 1000, 2)})
        st.table(pd.DataFrame(rows))

# ------------------------------------------------------------------ tab: experiments
with tab_exp:
    st.write("Random timetables are generated and each method tries to solve them. "
             "More tasks = harder problem.")
    n_tasks = st.slider("Tasks per timetable", 3, 9, 6)
    n_inst = st.slider("Number of random timetables", 50, 500, 200, step=50)
    if st.button("Run experiment"):
        with st.spinner("Running..."):
            rows = run_experiment(n_inst, n_tasks, seed=1, max_per_day=3, per_task_day=2)
        df = pd.DataFrame(rows).set_index("Method")
        st.dataframe(df, width="stretch")
        st.bar_chart(df[["Fully solved (%)", "Hours scheduled (%)"]])
        st.caption("Rules used here: max 3 hours/day, max 2 hours of one task per day, "
                   "free window 17:00-22:00 with ~35% of slots randomly busy.")

# ------------------------------------------------------------------ tab: how it works
with tab_how:
    st.markdown("""
**The problem** is a *Constraint Satisfaction Problem*: place every study hour into a free slot while obeying
the rules (deadline, daily cap, spread limit, no double-booking).

**Greedy (FCFS, naive)** goes through tasks in the order you typed them and drops each hour into the earliest
legal slot. It never changes its mind, so early tasks can steal slots that urgent tasks need.

**Greedy (EDF)** does the same but handles the *earliest deadline first*. A smarter ordering fixes most failures.

**Backtracking** is depth-first search: place one hour, move on, and if a later hour has nowhere to go,
*undo* the last choice and try another slot. It is slower but can recover from bad early choices.
A step limit stops it from running forever on impossible timetables.

#### ⚠️ Known limitations
- The **Experiments** tab uses *randomly generated* timetables, not real students' schedules.
- Backtracking has a **step limit**, so on very large problems it may stop before scheduling everything.
- In our runs backtracking only beats EDF greedy by a little — a good ordering rule (EDF) already solves most of this problem.
- The defaults (e.g. max 3 h/day, max 2 h of one task/day) are *chosen settings*; other rules produce different numbers.

#### 💡 A service idea (an idea, not a launched product)
Students could use it free; tutoring centres and small schools could pay for a version that also
schedules classrooms or exam invigilators. The same solver that builds one student's week can build
a whole school's week — just with a larger list of slots and rooms.
""")
