"""
Serialises scraped data to JSON files under the output/ directory.

Output layout:
  output/
    <year>.json            — all workouts (completed + missed) for that year
    exercise_history.json  — per-exercise history across all years
"""

from __future__ import annotations

import json
import os
from collections import defaultdict

from cryptography.fernet import Fernet

from config import DATA_ENCRYPTION_KEY
from scraper.models import ExerciseHistory, Workout


def export(
    workouts: list,
    exercise_histories: list,
    output_dir: str,
) -> None:
    os.makedirs(output_dir, exist_ok=True)

    # Split workouts by year
    by_year: dict = defaultdict(list)
    for w in sorted(workouts, key=lambda w: (w.due or w.created_at or "")):
        year = str(w.due.year) if w.due else "unknown"
        by_year[year].append(w.model_dump(mode="json"))

    for year, data in sorted(by_year.items()):
        _write_json(os.path.join(output_dir, f"{year}.json"), data)

    _write_json(
        os.path.join(output_dir, "exercise_history.json"),
        [h.model_dump(mode="json") for h in exercise_histories],
    )


def _write_json(path: str, data: object) -> None:
    plaintext = json.dumps(data, ensure_ascii=False, indent=2, default=str).encode("utf-8")
    encrypted = Fernet(DATA_ENCRYPTION_KEY.encode()).encrypt(plaintext)
    with open(path, "wb") as f:
        f.write(encrypted)
