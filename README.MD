# Sprint Training Analyser

I'm training towards running sub-11 seconds in the 100m and preparing for the indoor season with TUD and Raheny Shamrocks. This daily log compares sleep, weather and how I felt before training with the effort I recorded afterwards. [Assignment brief](dataset_assignment.md)

## Questions

1. Does more sleep the night before correspond to a session feeling easier?
2. How does perceived effort vary across weather conditions?
3. Does a better pre-session felt rating correspond to lower perceived exertion?

## Data dictionary

| Column | Type | Units or values | Meaning |
|---|---|---|---|
| date | Date | YYYY-MM-DD | Calendar day of the observation, including rest days |
| time | Optional time | HH:MM | Session start in local time |
| session_type | Category | blocks, flys, gym, hills, rest, sled pulls, sled/blocks, up-backs | Type of training recorded that day |
| duration_min | Integer | Minutes | Session length, blank on rest days |
| intensity_rpe | Integer | 1–10 | Self-rated perceived exertion. Higher means harder. Blank on rest days or when unrecorded |
| sleep_hours | Decimal | Hours | Sleep the night before the logged day |
| felt_rating | Ordered rating | 1–5 | How I felt before training, or how I felt that day on rest days. Higher means better |
| weather | Category | warm, cold, rain | Weather label recorded for the day |

## Instructions for use

From the repository folder, create an environment and open the desktop app.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

The desktop app opens on **Training log**. Filter by session type, then select **Charts** to compare sleep, weather and pre-session feeling. Each chart has its own tab. **Add observation** saves one observed day to the CSV and refreshes the log and charts. Rest days disable the training-only fields. The desktop app uses Tkinter and requires a graphical display. Run `python -m tkinter` to check your Python installation can open a Tk window.

For the terminal interface, run `python menu.py`. Choose **1** to see all days, **2–5** to compare group averages, **6** to generate charts, **7** to filter by session type or **8** to record today's observation. Option **0** exits. On a headless machine, use `MPLBACKEND=Agg python menu.py` to save the charts to disk.

![Sprint Training Analyser menu and blocks filter results](images/menu-example.png)

## How it works

The menu validates the CSV and refreshes the SQLite table on startup. Running `python database.py` also rebuilds the table and prints the SQL summaries. The SQL queries filter out missing RPE, group by the selected attribute and report the mean and number of rated sessions. The charts use pandas to read the same table. Running `python analysis.py` regenerates them directly after loading the database.

Adding an observation validates it and asks for confirmation. A successful save updates the CSV and SQLite. A second entry for today is refused because this project tracks one row per day. Invalid values stop an import and identify the affected CSV line. A missing training RPE produces a warning and leaves the other measurements available.

## Findings

From 1 November to 1 December 2026 the CSV contains **31 days**. Nine are rest days. Of 22 training sessions, 21 have a recorded RPE. The 26 November gym session has a duration and felt rating but no RPE.

| Question | Results for sessions with a recorded RPE | Interpretation |
|---|---|---|
| Sleep | Mean RPE after 7 hours was 7.67 (6 sessions), after 7.5 hours 7.00 (2), after 8 hours 6.17 (12), and after 9 hours 8.00 (1). | The 8-hour group averaged 1.50 points below the 7-hour group. Within gym sessions the corresponding means were 5.57 (7) and 8.00 (1). One 7-hour gym session gives too little evidence to isolate sleep from the planned workout. |
| Weather | Warm days averaged 6.88 (8), cold days 6.78 (9) and rainy days 6.50 (4). | The largest difference was 0.38 points. The comparison mixes gym and track sessions. These ratings measure perceived effort. Sprint times would be needed to answer a question about speed. |
| Pre-session feeling | Felt ratings of 3, 4 and 5 corresponded to mean RPEs of 7.60 (5), 6.67 (9) and 5.80 (5). Ratings 1 and 2 had one session each. | Among the three most frequent ratings, feeling better before training went with lower perceived effort. The two lowest ratings have too few observations to establish a consistent pattern across the whole scale. |

The 1 December pre-race gym session lasted 30 minutes and had an RPE of 1. It is included in all reported results. As a sensitivity check, omitting just that session raises the 8-hour mean from 6.17 to 6.64. The training plan helps explain why sessions following similar sleep can feel very different.

![Mean perceived exertion grouped by hours slept](charts/sleep_vs_rpe.png)

[Weather comparison](charts/weather_vs_rpe.png) · [Pre-session feeling and RPE](charts/felt_vs_rpe.png)

## What I learned

I noticed that training generally felt easier after a longer night's sleep. After eight hours, I rated my sessions 6.17 out of 10 for effort on average, compared with 7.67 after seven hours. The type of workout also mattered, especially the light gym session before my race. Seeing that pattern made me want to be more consistent with my sleep so I can feel better in training and give myself a better chance of performing well.

## Collection record and limitations

I used my daily notes to record how much sleep I got the night before. On training days, I rated how I felt on a scale of 1–5 during my commute, about an hour before training. After the session, I rated how hard it felt on the 1–10 RPE scale. This gave me two ratings to compare for each session where I recorded both.

The CSV has one dated row for every day in the period. Its visible GitHub updates occurred on 1, 16, 23 and 24 November and 1 December. Those dates establish when batches reached the repository. The log preserves the missing gym RPE and the distinction between rest and training. A comparison of perceived effort across one athlete's training month cannot establish causation.

## Training sessions

![Athlete accelerating with a sled on an indoor track](images/2026-11-23-sled-start.jpg)

**23 November 2026** — Sled acceleration during the session logged as `sled/blocks`.

![Athletes accelerating from their starts on an indoor track](images/2026-11-30-block-starts.jpg)

**30 November 2026** — Indoor starts during the session logged as `blocks`.

## Project files and references

| File | Purpose |
|---|---|
| data/sprint_log.csv | Source observations |
| database.py | CSV validation, SQLite loading and persistence |
| sprint_data.db | Queryable SQLite copy of the log |
| main.py | Desktop app with a filterable log, chart tabs and daily entry form |
| menu.py | Interactive exploration and daily entry |
| analysis.py | Grouped pandas analysis and matplotlib figures |
| charts/ | Three generated figures |
| requirements.txt | Python dependencies |

The assignment supplies the project brief and README structure. Software documentation for the libraries used is available for [SQLite in Python](https://docs.python.org/3/library/sqlite3.html), [pandas GroupBy](https://pandas.pydata.org/docs/user_guide/groupby.html) and [matplotlib](https://matplotlib.org/stable/users/index.html).
