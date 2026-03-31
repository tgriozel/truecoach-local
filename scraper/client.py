"""
TrueCoach API client.

Core endpoint:
  GET /proxy/api/clients/{client_id}/workouts
      ?states=completed&order=asc&page=N&per_page=50

Each response is a compound document with three parallel arrays:
  workouts[]       — workout metadata
  workout_items[]  — exercise entries for all workouts in the page (linked by workout_id)
  comments[]       — comments for all workouts in the page (linked by workout_id)
  meta             — { page, total_pages, per_page, total_count }

We join items and comments to their parent workout after fetching each page.
"""

from __future__ import annotations

import time
from datetime import date
from typing import Generator, List, Optional

import requests

from config import API_BASE
from scraper.models import Comment, ExerciseHistory, ExerciseOccurrence, Workout, WorkoutItem

PER_PAGE = 50
MAX_RETRIES = 5


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def get_client_id(session: requests.Session, user_id: int) -> str:
    """Return the client ID for the given user_id.

    Fetches the user record — which contains a client_id field — using the
    user_id obtained from the OAuth token response.
    """
    data = _get(session, f"/users/{user_id}")
    # Response may be {"user": {...}} or the object directly
    user = data.get("user", data) if isinstance(data, dict) else {}
    client_id = user.get("client_id")
    if client_id:
        return str(client_id)
    raise RuntimeError(
        f"Could not find client_id in /users/{user_id} response: {data}"
    )


def iter_completed_workouts(
    session: requests.Session,
    client_id: str,
) -> Generator[Workout, None, None]:
    """Yield all completed workouts in chronological order."""
    yield from _iter_workouts(session, client_id, states="completed")


def iter_exercise_histories(
    session: requests.Session,
    client_id: str,
    exercise_names: list,
    delay: float = 0.3,
) -> Generator[ExerciseHistory, None, None]:
    """For each unique exercise name, fetch its full history via v2/workout_items.

    Only queries exercises from non-circuit workout items (real exercises, not
    block headers like "ACTIVATE" or "BLOC 1"). Uses a delay between requests
    to avoid rate limiting.
    """
    seen: set = set()
    for raw_name in exercise_names:
        name = raw_name.strip()
        key = name.lower()
        if not name or key in seen:
            continue
        seen.add(key)

        time.sleep(delay)

        data = _get(session, "/v2/workout_items", params={
            "client_id": client_id,
            "query": name,
            "state": "completed",
        })

        # Find the exercise library entry with the closest name match (for video URL)
        video_url = None
        for ex in _unwrap_list(data, ("exercises",)):
            if ex.get("exercise_name", "").strip().lower() == key:
                video_url = ex.get("url")
                break

        workouts_by_id = {w["id"]: w for w in _unwrap_list(data, ("workouts",))}

        comments_by_workout: dict = {}
        for c in _unwrap_list(data, ("comments",)):
            comments_by_workout.setdefault(c.get("workout_id"), []).append(c)

        occurrences = []
        for wi in _unwrap_list(data, ("workout_items",)):
            if wi.get("name", "").strip().lower() != key:
                continue
            workout = workouts_by_id.get(wi.get("workout_id"), {})
            occurrences.append(ExerciseOccurrence(
                workout_item_id=wi["id"],
                workout_id=wi["workout_id"],
                workout_title=workout.get("title"),
                due=workout.get("due"),
                info=wi.get("info"),
                result=wi.get("result") or None,
                state=wi.get("state", ""),
                comments=[
                    Comment.from_api(c)
                    for c in comments_by_workout.get(wi.get("workout_id"), [])
                ],
            ))

        occurrences.sort(key=lambda o: o.due or date.min)

        if occurrences:
            yield ExerciseHistory(name=name, video_url=video_url, occurrences=occurrences)


def iter_missed_workouts(
    session: requests.Session,
    client_id: str,
) -> Generator[Workout, None, None]:
    """Yield all missed workouts in chronological order."""
    yield from _iter_workouts(session, client_id, states="missed")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _iter_workouts(
    session: requests.Session,
    client_id: str,
    states: str,
) -> Generator[Workout, None, None]:
    path = f"/clients/{client_id}/workouts"
    page = 1

    while True:
        data = _get(session, path, params={
            "states": states,
            "order": "asc",
            "page": page,
            "per_page": PER_PAGE,
        })

        raw_workouts = _unwrap_list(data, ("workouts",))
        raw_items = _unwrap_list(data, ("workout_items",))
        raw_comments = _unwrap_list(data, ("comments",))
        meta = data.get("meta", {}) if isinstance(data, dict) else {}

        # Index items and comments by workout_id for fast join
        items_by_workout: dict = {}
        for ri in raw_items:
            wid = ri.get("workout_id")
            items_by_workout.setdefault(wid, []).append(ri)

        comments_by_workout: dict = {}
        for rc in raw_comments:
            wid = rc.get("workout_id")
            comments_by_workout.setdefault(wid, []).append(rc)

        for rw in raw_workouts:
            wid = rw.get("id")
            workout = Workout(
                id=wid,
                title=rw.get("title"),
                due=rw.get("due"),
                state=rw.get("state", ""),
                warmup=rw.get("warmup") or None,
                cooldown=rw.get("cooldown") or None,
                created_at=rw.get("created_at"),
                updated_at=rw.get("updated_at"),
            )

            # Sort items by position
            raw_wi = sorted(items_by_workout.get(wid, []), key=lambda x: x.get("position", 0))
            workout.workout_items = [WorkoutItem(**_normalize_item(wi)) for wi in raw_wi]

            workout.comments = [
                Comment.from_api(c) for c in comments_by_workout.get(wid, [])
            ]

            yield workout

        total_pages = meta.get("total_pages", 1)
        if page >= total_pages:
            break
        page += 1


def _normalize_item(raw: dict) -> dict:
    """Normalise a raw workout_item dict before passing to WorkoutItem()."""
    return {
        "id": raw["id"],
        "workout_id": raw["workout_id"],
        "name": raw.get("name") or "",
        "info": raw.get("info") or None,
        "result": raw.get("result") or None,
        "state": raw.get("state") or "",
        "is_circuit": raw.get("is_circuit", False),
        "position": raw.get("position", 0),
        "exercise_id": raw.get("exercise_id"),
        "selected_exercises": raw.get("selected_exercises") or [],
        "attachments": raw.get("attachments") or [],
        "created_at": raw.get("created_at"),
    }


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

def _get(session: requests.Session, path: str, params: Optional[dict] = None) -> dict:
    url = f"{API_BASE}{path}"
    for attempt in range(MAX_RETRIES):
        resp = session.get(url, params=params)
        if resp.status_code == 429:
            time.sleep(2 ** attempt)
            continue
        resp.raise_for_status()
        return resp.json()
    raise RuntimeError(f"Exceeded {MAX_RETRIES} retries on {url}")


def _unwrap_list(data: object, keys: tuple) -> list:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in keys:
            if key in data and isinstance(data[key], list):
                return data[key]
    return []
