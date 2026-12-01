"""Start the sprint training analyser with python3 menu.py."""

import sqlite3
from datetime import date

from database import DATABASE, GROUPS, SESSIONS, WEATHER, load_sessions, show_average

MENU = """
Sprint Training Analyser

  1  View training log          6  Show charts
  2  Effort by session type     7  Filter by session type
  3  Effort by sleep hours      8  Add today's observation
  4  Effort by weather          0  Exit
  5  Effort by felt rating"""


def view_sessions(conn, session_type=None):
    query = """SELECT date, time, session_type, duration_min, intensity_rpe,
                      sleep_hours, felt_rating, weather
               FROM training_sessions"""
    if session_type is None:
        rows = conn.execute(query + " ORDER BY date").fetchall()
    else:
        rows = conn.execute(query + " WHERE session_type = ? ORDER BY date", (session_type,)).fetchall()

    title = "Training log" if session_type is None else f"Training log / {session_type}"
    print(f"\n{title} ({len(rows)} records)")
    if not rows:
        print("No matching sessions.")
        return
    print(f"{'Date':10}  {'Start':5}  {'Session':11}  {'Min':>3}  {'RPE':>3}  {'Sleep h':>7}  {'Felt':>4}  Weather")
    for day, start, session, minutes, rpe, sleep, felt, weather in rows:
        print(f"{day:10}  {start or '—':5}  {session:11}  {minutes or '—':>3}  "
              f"{rpe or '—':>3}  {sleep:>7g}  {felt:>4}  {weather}")


def ask_session_type() -> str:
    session = input(f"Session type ({', '.join(SESSIONS)}): ").strip().lower()
    if session not in SESSIONS:
        raise ValueError("Unknown session type.")
    return session


def add_today(conn):
    today = date.today().isoformat()
    exists = conn.execute("SELECT id FROM training_sessions WHERE date = ?", (today,)).fetchone()
    if exists:
        print(f"An entry for {today} already exists.")
        return

    row = {"date": today, "session_type": ask_session_type(),
           "time": "", "duration_min": "", "intensity_rpe": ""}
    if row["session_type"] != "rest":
        row["time"] = input("Start time HH:MM (optional): ")
        row["duration_min"] = input("Duration in minutes: ")
        row["intensity_rpe"] = input("RPE 1-10 (blank if unrecorded): ")
    row["sleep_hours"] = input("Sleep hours: ")
    row["felt_rating"] = input("Felt rating 1-5: ")
    row["weather"] = input(f"Weather ({', '.join(WEATHER)}): ")
    for key, value in row.items():
        print(f"{key}: {value}")
    if input("Save this observation [y/N]? ").strip().lower() == "y":
        load_sessions(conn, row)
        print("Observation saved.")
    else:
        print("Entry cancelled.")


def main():
    with sqlite3.connect(DATABASE) as conn:
        load_sessions(conn)
        while True:
            print(MENU)
            choice = input("Enter your choice: ").strip()
            try:
                if choice == "0":
                    return
                elif choice == "1":
                    view_sessions(conn)
                elif choice in GROUPS:
                    show_average(conn, choice)
                elif choice == "6":
                    from analysis import show_charts
                    show_charts(conn)
                elif choice == "7":
                    view_sessions(conn, ask_session_type())
                elif choice == "8":
                    add_today(conn)
                else:
                    print("Invalid choice. Please enter a number from 0 to 8.")
            except (ValueError, OSError, sqlite3.Error, ImportError) as error:
                print(error)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sqlite3.Error) as error:
        raise SystemExit(f"Unable to load training log: {error}")
