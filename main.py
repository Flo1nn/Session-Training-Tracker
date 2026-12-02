"""Desktop interface for the sprint training log. Run with python3 main.py."""

import sqlite3
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import pandas as pd

from analysis import build_figures
from database import DATABASE, SESSIONS, WEATHER, load_sessions


def training_log(page, conn):
    """Show every logged day, with an optional session-type filter."""
    toolbar = ttk.Frame(page)
    toolbar.pack(fill="x", pady=(0, 10))
    ttk.Label(toolbar, text="Session type").pack(side="left")
    selected = tk.StringVar(value="All")
    picker = ttk.Combobox(toolbar, textvariable=selected, values=("All", *SESSIONS),
                          state="readonly", width=14)
    picker.pack(side="left", padx=10)
    count = ttk.Label(toolbar)
    count.pack(side="right")

    columns = ("Date", "Start", "Session", "Minutes", "RPE / 10", "Sleep (h)", "Felt / 5", "Weather")
    table = ttk.Treeview(page, columns=columns, show="headings", selectmode="browse")
    for label, width in zip(columns, (105, 65, 110, 75, 75, 75, 65, 80)):
        table.heading(label, text=label)
        table.column(label, width=width, minwidth=45, anchor="center")
    scroll = ttk.Scrollbar(page, command=table.yview)
    table.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    table.pack(fill="both", expand=True)

    def refresh(event=None):
        table.delete(*table.get_children())
        query = """SELECT date, time, session_type, duration_min, intensity_rpe,
                          sleep_hours, felt_rating, weather FROM training_sessions"""
        params = ()
        if selected.get() != "All":
            query += " WHERE session_type = ?"
            params = (selected.get(),)
        rows = conn.execute(query + " ORDER BY date DESC", params).fetchall()
        for row in rows:
            table.insert("", "end", values=["—" if value is None else value for value in row])
        count.configure(text=f"{len(rows)} records")

    picker.bind("<<ComboboxSelected>>", refresh)
    refresh()
    return refresh


def observation_form(page, conn, on_save):
    """Collect today's measurements and pass them to the shared CSV loader."""
    fields = {}
    labels = [
        ("session_type", "Session type", SESSIONS),
        ("time", "Start time (HH:MM, optional)", None),
        ("duration_min", "Duration (minutes)", None),
        ("intensity_rpe", "Perceived effort (1–10, optional)", None),
        ("sleep_hours", "Sleep last night (hours)", None),
        ("felt_rating", "Pre-session feeling (1–5)", None),
        ("weather", "Weather", WEATHER),
    ]
    for index, (key, label, options) in enumerate(labels):
        ttk.Label(page, text=label).grid(row=index, column=0, sticky="w", pady=5)
        if options:
            field = ttk.Combobox(page, values=options, state="readonly", width=23)
        else:
            field = ttk.Entry(page, width=25)
        field.grid(row=index, column=1, sticky="w", padx=18)
        fields[key] = field

    def change_session(event=None):
        rest = fields["session_type"].get() == "rest"
        for key in ("time", "duration_min", "intensity_rpe"):
            field = fields[key]
            if rest:
                field.delete(0, "end")
            field.configure(state="disabled" if rest else "normal")

    def save():
        row = {key: field.get().strip() for key, field in fields.items()}
        row["date"] = date.today().isoformat()
        try:
            load_sessions(conn, row)
        except (ValueError, sqlite3.Error, OSError) as error:
            messagebox.showerror("Could not save observation", str(error))
            return
        on_save()
        messagebox.showinfo("Training log", f"Saved observation for {row['date']}.")

    fields["session_type"].bind("<<ComboboxSelected>>", change_session)
    ttk.Button(page, text="Save today's observation", command=save).grid(
        row=len(labels), column=1, sticky="w", padx=18, pady=14)


def main():
    root = tk.Tk()
    root.title("Sprint Training Analyser")
    root.geometry("920x600")
    root.minsize(720, 470)
    with sqlite3.connect(DATABASE) as conn:
        try:
            load_sessions(conn)
        except (ValueError, OSError, sqlite3.Error) as error:
            messagebox.showerror("Unable to load training log", str(error))
            root.destroy()
            return

        ttk.Label(root, text="Sprint Training Analyser", font=("Helvetica", 22, "bold")).pack(
            anchor="w", padx=20, pady=(18, 12))
        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        log, charts, form = [ttk.Frame(tabs, padding=14) for _ in range(3)]
        tabs.add(log, text="Training log")
        tabs.add(charts, text="Charts")
        tabs.add(form, text="Add observation")
        refresh_log = training_log(log, conn)

        def refresh_charts():
            for child in charts.winfo_children():
                child.destroy()
            plots = ttk.Notebook(charts)
            plots.pack(fill="both", expand=True)
            data = pd.read_sql_query("SELECT * FROM training_sessions", conn)
            figures = build_figures(data, Figure)
            for label, fig in zip(("Sleep", "Weather", "Felt rating"), figures.values()):
                panel = ttk.Frame(plots)
                plots.add(panel, text=label)
                canvas = FigureCanvasTkAgg(fig, master=panel)
                canvas.draw()
                canvas.get_tk_widget().pack(fill="both", expand=True)

        def after_save():
            refresh_log()
            refresh_charts()
            tabs.select(log)

        refresh_charts()
        observation_form(form, conn, after_save)
        root.mainloop()


if __name__ == "__main__":
    main()
