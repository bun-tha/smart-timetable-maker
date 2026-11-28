"""
Generate slide-ready output for the demo backup plan, WITHOUT a live browser.

Run with:  python make_results_chart.py
Writes:
  results.csv        (the numbers, reproducible thanks to the fixed seed)
  results_chart.png  (grouped bar chart of Fully solved % vs Hours scheduled %)

This gives you a screenshot for the slides even if you can't rerun the app live.
"""

import pandas as pd

from scheduler import run_experiment

try:
    import matplotlib
    matplotlib.use("Agg")            # no display/window needed
    import matplotlib.pyplot as plt
except ImportError:
    plt = None


def main():
    # Fixed seed -> anyone who reruns this gets the exact same numbers.
    rows = run_experiment(n_instances=200, n_tasks=6, seed=1,
                          max_per_day=3, per_task_day=2)
    df = pd.DataFrame(rows).set_index("Method")

    df.to_csv("results.csv")
    print("Saved: results.csv")
    print(df.to_string())

    if plt is None:
        print("\nmatplotlib not installed - skipping the PNG. "
              "Install with: pip install matplotlib")
        return

    x_pos = list(range(len(df)))
    width = 0.38
    fig, ax = plt.subplots(figsize=(9, 5))
    b1 = ax.bar([i - width / 2 for i in x_pos], df["Fully solved (%)"], width,
                label="Fully solved (%)", color="#4F46E5")
    b2 = ax.bar([i + width / 2 for i in x_pos], df["Hours scheduled (%)"], width,
                label="Hours scheduled (%)", color="#0EA5E9")

    for rect in list(b1) + list(b2):
        h = rect.get_height()
        ax.annotate(f"{h:.0f}",
                    (rect.get_x() + rect.get_width() / 2, h),
                    ha="center", va="bottom", fontsize=9)

    ax.set_xticks(x_pos)
    ax.set_xticklabels(df.index, fontsize=9)
    ax.set_ylim(0, 105)
    ax.set_ylabel("%")
    ax.set_title("Smart Timetable Maker - solver comparison\n"
                 "200 random timetables, 6 tasks each, seed=1")
    ax.legend(loc="lower right")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig("results_chart.png", dpi=150)
    print("\nSaved: results_chart.png")


if __name__ == "__main__":
    main()