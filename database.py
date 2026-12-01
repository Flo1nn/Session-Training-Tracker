"""Validate the sprint log and rebuild its SQLite query table."""

import csv
import sqlite3
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATABASE = ROOT / "sprint_data.db"
LOG = ROOT / "data/sprint_log.csv"
FIELDS = "date time session_type duration_min intensity_rpe sleep_hours felt_rating weather".split()
SESSIONS = ("blocks", "flys", "gym", "hills", "rest", "sled pulls", "sled/blocks", "up-backs")
WEATHER = ("warm", "cold", "rain")


def number(row, field, convert, low, high, optional=False):
    value = row[field]
    if optional and not value:
        return None
    try:
        result = convert(value)
    except ValueError:
        raise ValueError(f"{field} needs a number") from None
    if not low <= result <= high:
        raise ValueError(f"{field} must be between {low} and {high}")
    return result


def parse_row(row: dict) -> tuple:
    """Return typed SQL values or explain which measurement needs attention."""
    if set(row) != set(FIELDS) or None in row.values():
        raise ValueError("wrong number of CSV fields")
    row = {key: value.strip() for key, value in row.items()}
    for key, fmt in (("date", "%Y-%m-%d"), ("time", "%H:%M")):
        if key == "time" and not row[key]:
            continue
        if datetime.strptime(row[key], fmt).strftime(fmt) != row[key]:
            raise ValueError(f"{key} must use {fmt}")
    session = row["session_type"].lower()
    weather = row["weather"].lower()
    if session not in SESSIONS or weather not in WEATHER:
        raise ValueError("unrecognised session type or weather")
    rest = session == "rest"
    duration = number(row, "duration_min", int, 1, 1440, optional=rest)
    rpe = number(row, "intensity_rpe", int, 1, 10, optional=True)
    if rest and (duration is not None or rpe is not None):
        raise ValueError("leave rest-day duration and RPE blank")
    sleep = number(row, "sleep_hours", float, 0, 24)
    felt = number(row, "felt_rating", int, 1, 5)
    return row["date"], row["time"] or None, session, duration, rpe, sleep, felt, weather


def read_csv() -> list:
    with LOG.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != FIELDS:
            raise ValueError("unexpected CSV header")
        return list(reader)


def save_csv(rows: list) -> None:
    # Finish writing the new file before replacing the original log.
    pending = LOG.with_suffix(".tmp")
    try:
        with pending.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        pending.replace(LOG)
    finally:
        pending.unlink(missing_ok=True)


def load_sessions(conn, new_row=None) -> int:
    """Read the CSV, validate each day and load it into SQLite."""
    with conn:
        # Only one copy of the menu can update the log at a time.
        conn.execute("BEGIN IMMEDIATE")
        rows = read_csv()
        if new_row is not None:
            for row in rows:
                if row["date"] == new_row["date"]:
                    raise ValueError("An entry for today already exists.")
            rows.append(new_row)

        conn.execute("""CREATE TABLE IF NOT EXISTS training_sessions (
            id INTEGER PRIMARY KEY, date TEXT NOT NULL, time TEXT,
            session_type TEXT NOT NULL, duration_min INTEGER, intensity_rpe INTEGER,
            sleep_hours REAL, felt_rating INTEGER, weather TEXT)""")
        conn.execute("DELETE FROM training_sessions")
        for line, row in enumerate(rows, start=2):
            try:
                values = parse_row(row)
            except ValueError as error:
                raise ValueError(f"CSV line {line}: {error}") from error
            conn.execute("""INSERT INTO training_sessions
                (id, date, time, session_type, duration_min, intensity_rpe,
                 sleep_hours, felt_rating, weather)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""", (line - 1,) + values)
            if row["session_type"].strip().lower() != "rest" and not row["intensity_rpe"].strip():
                print(f"{row['date']}: missing training RPE; excluded from RPE comparisons")
        if new_row is not None:
            save_csv(rows)
    return len(rows)


# Menu choices map to fixed SQL column names and sort orders.
GROUPS = {
    "2": ("session_type", "average DESC"),
    "3": ("sleep_hours", "sleep_hours"),
    "4": ("weather", "average DESC"),
    "5": ("felt_rating", "felt_rating"),
}


def show_average(conn, choice: str) -> None:
    column, order = GROUPS[choice]
    query = f"""SELECT {column}, ROUND(AVG(intensity_rpe), 2) AS average, COUNT(*)
                FROM training_sessions
                WHERE intensity_rpe IS NOT NULL AND {column} IS NOT NULL
                GROUP BY {column}
                ORDER BY {order}"""
    labels = {"2": "Session type", "3": "Sleep (hours)", "4": "Weather", "5": "Felt (1–5)"}
    print("\nPerceived effort by " + column.replace("_", " "))
    print(f"{labels[choice]:<15}  {'Mean RPE / 10':>13}  {'Rated sessions':>14}")
    for group, average, count in conn.execute(query):
        print(f"{group:<15}  {average:>13.2f}  {count:>14}")


if __name__ == "__main__":
    with sqlite3.connect(DATABASE) as connection:
        try:
            print("Total records in database:", load_sessions(connection))
            for choice in GROUPS:
                show_average(connection, choice)
        except (ValueError, sqlite3.Error, OSError) as error:
            raise SystemExit(str(error))
