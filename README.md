# 📅 Smart Timetable Maker

An interactive **constraint-satisfaction** demo built for ICT 309 — *Fundamentals of AI*.
It turns your weekly tasks into a conflict-free study timetable and compares two classic
AI search strategies — **greedy search** and **backtracking** — right in the browser.

## 🚀 Live demo

The app is live — open it from any device, no install needed:

```
https://smart-timetable-maker.streamlit.app/
```

Deployed via **Streamlit Community Cloud** from the public GitHub repo:
[`bun-tha/smart-timetable-maker`](https://github.com/bun-tha/smart-timetable-maker).
Note: on the free tier the app **sleeps** when unused and wakes on the first visit
(takes a few seconds).

## ✨ Features

- **Rule-driven timetable** — set the max hours per day, the max hours of one task per day,
  a free-time window, days off, and block specific (busy) hours.
- **Three solvers, one click** — compare *Greedy (FCFS, naive)*, *Greedy (EDF)* and full
  *Backtracking* on the same tasks.
- **Colour-coded weekly grid** — every task gets its own colour, with a legend and a CSV download.
- **Randomised experiments** — generate hundreds of random timetables and see how often each
  solver succeeds and how fast it runs.

## 🧠 The problem

This is a **Constraint Satisfaction Problem** (CSP):

- Every **task** needs a number of 1-hour study blocks (no splitting mid-hour).
- Every task has a **deadline day** (`Mon … Sun`) — blocks go on or before it.
- Every block must land in a **free slot**; busy slots are off-limits, one block per slot.
- **Daily cap** — at most `max_per_day` study hours on any single day.
- **Spread rule** — a task can claim at most `per_task_day` hours on any single day.

### The solvers

| Solver | Idea | Trade-off |
|--------|------|-----------|
| **Greedy (FCFS, naive)** | Places tasks in the order you typed them. Never changes its mind. | Fast, but early tasks steal slots that urgent tasks need. |
| **Greedy (EDF)** | Same, but processes *earliest deadlines first* (ties → more hours first). | Usually far better; still can't undo a bad pick. |
| **Backtracking** | Depth-first search: place a block, recurse, and **undo** if a later block gets stuck. | Slower, but can recover from early bad choices. |

## 🚀 Getting started

Requires **Python 3.9+**. Install dependencies then launch:

```bash
# from the project folder
pip install -r requirements.txt
streamlit run app.py
```

Your browser opens at `http://localhost:8501`.

> `app.py` validates your input before scheduling: duplicate task names are renamed,
> and rows with an empty name, `0` hours or a missing deadline are skipped with a warning.

### Try the solvers headlessly

```bash
python scheduler.py
```
This runs a small experiment and prints how often each method fully schedules a random timetable.

## 📁 Project structure

```
Smart Time Maker/
├── app.py                 # Streamlit interface (UI, controls, grid, validation)
├── scheduler.py           # The AI: Task/Result models, 3 solvers, input cleaning, experiments
├── test_scheduler.py      # Automatic invariant checks (no deps needed to run)
├── make_results_chart.py  # Saves a slide-ready results chart + CSV (for the demo backup)
├── requirements.txt       # Python dependencies
└── .streamlit/
    └── config.toml        # Theme looks + server settings
```

## 🧪 Experiments tab

The **Experiments** tab generates `n` random timetables (with a fixed seed for reproducibility)
and reports, for each solver:

- **Fully solved (%)** — share of timetables completed with zero conflicts.
- **Hours scheduled (%)** — share of all requested blocks placed.
- **Avg time (ms)** — solver runtime.

More tasks per timetable makes the problem harder and widens the gap between naive greedy
and the smarter methods.

> The experiments run on a **fixed random seed**, so anyone who reruns them gets the exact
> same numbers — no live rerunning needed for reproducible results.

## ✅ Testing

Run the automatic checks after every change:

```bash
python test_scheduler.py      # plain-Python runner, no extra installs
pytest test_scheduler.py      # same tests, if you install pytest
```

Tests verify, for **every solver** (FCFS greedy, EDF greedy and backtracking) across many
random instances:

- no slot is used twice,
- no task is placed after its deadline,
- the daily cap (`max_per_day`) is never exceeded,
- the spread rule (`per_task_day`) is never exceeded,
- a task is never scheduled more hours than it asked for,
- every scheduled slot really is a free slot,
- `clean_tasks` drops invalid rows and renames duplicates.

## 📸 Demo backup & slides

If the laptop/projector/browser misbehaves, generate static output ahead of time:

```bash
python make_results_chart.py
```

This writes `results.csv` (reproducible — fixed seed) and `results_chart.png`, a grouped bar
chart of *Fully solved %* vs *Hours scheduled %* you can drop straight into your slides.
For a full backup you can also record a 1–2 minute screen capture of `streamlit run app.py`.

## ⚠️ Known limitations & challenges

Honest limits worth knowing (and worth stating in your report/challenges slide):

- The **experiments** use **randomly generated** timetables, not real students' schedules.
- **Backtracking has a step limit**, so on very large problems it may stop before finishing.
- Backtracking only **slightly beats EDF greedy** in our runs — a good ordering rule (EDF)
  already solves most of this problem.
- The rule settings used (max 3 h/day, max 2 h of one task/day) are **chosen**; other
  settings give different numbers.

## 🛠 Tech stack

- [Streamlit](https://streamlit.io) — UI
- [Pandas](https://pandas.pydata.org) — tables, grid & CSV export
- [Matplotlib](https://matplotlib.org) — slide chart generator (`make_results_chart.py`)
- Standard library only for the AI core (`random`, `time`, `dataclasses`, `collections`)

## 📄 License

Demo/educational project for ICT 309 — Fundamentals of AI.