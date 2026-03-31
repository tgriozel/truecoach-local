# truecoach-scraper

Scrapes the full workout history of a TrueCoach user and exports it to JSON, then lets you browse and search it locally.

## How to use

### 1. Scrape your data

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # fill in TRUECOACH_EMAIL and TRUECOACH_PASSWORD
python main.py
```

Output is written to `output/` — one JSON file per year (e.g. `2024.json`) and `exercise_history.json`.

### 2. Browse your data

```bash
python viewer.py              # opens http://localhost:8765 in your browser
```

The viewer has two tabs:
- **Workouts** — paginated list with coach instructions, your logged results, and comments. Filter by keyword or date range.
- **Exercises** — per-exercise history across all workouts, with a table of dates, instructions, and results.

---

## Technical overview

**Scraper** (`main.py` + `scraper/`): logs in via OAuth2 password grant, resolves your `client_id` from the user record, then paginates `GET /proxy/api/clients/{id}/workouts` for completed and missed workouts. Each response is a compound document — `workouts[]`, `workout_items[]`, and `comments[]` joined in memory. Exercise history is fetched separately via `GET /proxy/api/v2/workout_items?query=<name>`. Data is validated with Pydantic v2 and written as JSON split by year.

**Viewer** (`viewer.py`): stdlib-only (`http.server`). Serves a single embedded HTML page and a `/data` endpoint that merges the output JSON files. All rendering, filtering, and pagination run client-side in vanilla JS — no build step, no extra packages.
