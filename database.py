"""Validate the sprint log and rebuild its SQLite query table."""

import csv
import os
import sqlite3
import tempfile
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


def sync_log(new_row=None) -> tuple[int, list[str]]:
    """Serialize imports and additions. The CSV is the authoritative record."""
    conn = sqlite3.connect(DATABASE)
    try:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            with LOG.open(newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file)
                if reader.fieldnames != FIELDS:
                    raise ValueError("unexpected CSV header")
                rows = list(reader)
            if new_row is not None:
                if any(row["date"] == new_row["date"] for row in rows):
                    raise ValueError("this daily log already has an entry for today")
                rows.append(new_row)
            records, warnings = [], []
            for line, row in enumerate(rows, start=2):
                try:
                    record = parse_row(row)
                except ValueError as exc:
                    raise ValueError(f"CSV line {line}: {exc}") from exc
                if record[2] != "rest" and record[4] is None:
                    warnings.append(f"{record[0]}: missing training RPE; excluded from RPE comparisons")
                records.append(record)
            conn.execute("""CREATE TABLE IF NOT EXISTS training_sessions (
                id INTEGER PRIMARY KEY, date TEXT NOT NULL, time TEXT,
                session_type TEXT NOT NULL, duration_min INTEGER, intensity_rpe INTEGER,
                sleep_hours REAL, felt_rating INTEGER, weather TEXT)""")
            conn.execute("DELETE FROM training_sessions")
            conn.executemany("""INSERT INTO training_sessions
                (id,date,time,session_type,duration_min,intensity_rpe,sleep_hours,felt_rating,weather)
                VALUES (?,?,?,?,?,?,?,?,?)""", ((i, *r) for i, r in enumerate(records, 1)))
            if new_row is not None:
                # Replace the CSV atomically. A fresh launch always rebuilds SQLite from it.
                with tempfile.NamedTemporaryFile(dir=LOG.parent, delete=False) as temp:
                    path = Path(temp.name)
                try:
                    with path.open("w", newline="", encoding="utf-8") as file:
                        writer = csv.DictWriter(file, FIELDS, lineterminator="\n")
                        writer.writeheader()
                        writer.writerows(rows)
                    os.replace(path, LOG)
                finally:
                    path.unlink(missing_ok=True)
        return len(records), warnings
    finally:
        conn.close()


if __name__ == "__main__":
    try:
        total, notes = sync_log()
        print(f"Total records in database: {total}")
        for note in notes:
            print(note)
        from menu import average_rpe_by_session, sleep_vs_rpe, weather_vs_rpe, felt_vs_rpe
        for query in (average_rpe_by_session, sleep_vs_rpe, weather_vs_rpe, felt_vs_rpe):
            query()
    except (ValueError, sqlite3.Error, OSError) as exc:
        raise SystemExit(str(exc))
