"""Summarise rated training sessions and plot the three research questions."""

import sqlite3

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from database import DATABASE, ROOT


def rpe_summary(frame: pd.DataFrame, column: str) -> pd.DataFrame:
    """Summarise groups with a recorded RPE and report their sample sizes."""
    rated = frame.dropna(subset=[column, "intensity_rpe"])
    return rated.groupby(column)["intensity_rpe"].agg(["mean", "count"])


def plot_means(summary, xlabel, title, fig):
    ax = fig.subplots()
    bars = ax.bar(summary.index.astype(str), summary["mean"], color="#347785")
    labels = [f"{mean:.2f}\nn={count}" for mean, count in summary.itertuples(index=False)]
    ax.bar_label(bars, labels=labels, padding=3)
    ax.set(xlabel=xlabel, ylabel="Mean perceived exertion (1–10)", title=title, ylim=(0, 11.5))
    return fig


def plot_felt(frame: pd.DataFrame, fig):
    rated = frame.dropna(subset=["felt_rating", "intensity_rpe"])
    ax = fig.subplots()
    # Offset equal ratings horizontally so coincident sessions are visible.
    jitter = np.random.default_rng(42).uniform(-0.1, 0.1, len(rated))
    ax.scatter(rated["felt_rating"] + jitter, rated["intensity_rpe"], alpha=0.7)
    ax.set(xlabel="Pre-session felt rating (1–5)", ylabel="Perceived exertion (1–10)",
           title="How a session felt before and after training", xticks=range(1, 6),
           xlim=(0.5, 5.5), ylim=(0, 10.5))
    return fig


def build_figures(frame, make_figure):
    """Build the same three plots for the desktop window and terminal menu."""
    sleep = rpe_summary(frame, "sleep_hours")
    weather = rpe_summary(frame, "weather")
    return {
        "sleep_vs_rpe": plot_means(sleep, "Hours slept", "Sleep before training and perceived effort", make_figure()),
        "weather_vs_rpe": plot_means(weather, "Weather", "Weather and perceived effort", make_figure()),
        "felt_vs_rpe": plot_felt(frame, make_figure()),
    }


def show_charts(conn) -> None:
    frame = pd.read_sql_query("SELECT * FROM training_sessions", conn)
    charts = ROOT / "charts"
    charts.mkdir(exist_ok=True)
    gym = frame[frame["session_type"] == "gym"]
    print("Gym sessions grouped by sleep hours")
    print(rpe_summary(gym, "sleep_hours").round(2))
    figures = build_figures(frame, plt.figure)
    for name, fig in figures.items():
        fig.savefig(charts / f"{name}.png", dpi=180, bbox_inches="tight")
    plt.show()
    plt.close("all")


if __name__ == "__main__":
    with sqlite3.connect(DATABASE) as connection:
        show_charts(connection)
