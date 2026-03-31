# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Purpose

Scrape the full workout history of a TrueCoach user (given their credentials) and export it to JSON files. Output is designed for archiving and re-import into a custom visualization app or TrueCoach itself.

## Running the scraper

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # fill in TRUECOACH_EMAIL and TRUECOACH_PASSWORD
python main.py
```

Output is written to `output/`:
- `<year>.json` — all workouts (completed + missed) for that year
- `exercise_history.json` — per-exercise history across all years

## Architecture

```
main.py           → orchestrates auth → client_id discovery → fetch → export
config.py         → reads .env (TRUECOACH_EMAIL, TRUECOACH_PASSWORD)
scraper/
  auth.py         → OAuth2 password grant → POST /oauth/token → requests.Session with Bearer header
  client.py       → paginated GET /clients/{id}/workouts; joins workout_items + comments per page
  models.py       → Pydantic v2: Workout, WorkoutItem, Comment, Attachment, SelectedExercise
  exporter.py     → model_dump(mode="json") → JSON files under output/
viewer.py         → stdlib http.server + embedded HTML/vanilla JS; serves /data endpoint
```

## API

- **Auth**: `POST /proxy/api/oauth/token` — form-encoded `grant_type=password&username=&password=`; returns `{"access_token": ..., "user_id": ...}`. The `user_id` is used to resolve the `client_id` via `GET /users/{user_id}`.
- **Workouts**: `GET /proxy/api/clients/{client_id}/workouts?states=completed&order=asc&page=N&per_page=50`
- **Exercise history**: `GET /proxy/api/v2/workout_items?client_id=...&query=<name>&state=completed`

Each workouts response is a **compound document** with three parallel arrays:
```
workouts[]       — workout metadata (title, due date, state, warmup, cooldown)
workout_items[]  — ALL exercise entries for those workouts, linked by workout_id
comments[]       — ALL comments for those workouts, linked by workout_id
meta             — { page, total_pages, per_page, total_count }
```

**Required headers** (without these, workout endpoints return 404):
- `Role: Client`
- `X-Requested-With: XMLHttpRequest`

## Key model facts

- **`WorkoutItem`** is the real unit of work: `name` (exercise name), `info` (coach instructions), `result` (athlete's logged performance).
- **`WorkoutItem.is_circuit`**: True for block headers (e.g. "WARM UP", "METCON") — these still carry real `info` and `result` in HYROX-style workouts.
- **`Comment.commenter_type`** is `"client"` or `"trainer"`.
- **`WorkoutItem.id`** and `Workout.id` are integers (can be negative for items).
- There are no "programs" — history is a flat list of workouts.

## Python version

Python 3.9 (macOS system Python). Use `Optional[X]`, `List[X]`, `Dict[X,Y]` from `typing` — do NOT use `X | None`, `list[X]`, or `dict[X,Y]` syntax.
