"""Start the sprint training analyser with python3 menu.py."""

import sqlite3
from datetime import date

from database import DATABASE, GROUPS, SESSIONS, WEATHER, load_sessions, show_average

MENU = """
===== SPRINT TRAINING ANALYSER =====
1. View all training sessions
2. Average RPE by session type
3. Sleep vs RPE
4. Weather vs RPE
5. Felt rating vs RPE
6. View charts
7. Filter sessions by type
8. Add today's observation
0. Exit"""


def view_sessions(conn, session_type=None):
    query = """SELECT date, session_type, duration_min, intensity_rpe,
                      sleep_hours, felt_rating, weather
               FROM training_sessions"""
    if session_type is None:
        rows = conn.execute(query + " ORDER BY date").fetchall()
    else:
        rows = conn.execute(query + " WHERE session_type = ? ORDER BY date", (session_type,)).fetchall()

    for row in rows:
        print(row)
    print("Total records:", len(rows))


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
