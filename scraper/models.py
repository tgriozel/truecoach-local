"""
Pydantic v2 models mirroring the TrueCoach API's compound response shape.

The /clients/{id}/workouts endpoint returns three parallel arrays:
  workouts[]       — workout metadata
  workout_items[]  — all exercise entries for those workouts (linked via workout_id)
  comments[]       — all comments for those workouts (linked via workout_id)

WorkoutItem is the real unit of work: it has the coach's instructions (info),
the athlete's logged result, attached videos, and a position within the workout.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, field_validator


class Attachment(BaseModel):
    name: Optional[str] = None
    url: str
    mime_type: Optional[str] = None

    @field_validator("url", mode="before")
    @classmethod
    def pick_url(cls, v: Any) -> str:
        # API field is "attachmentUrl"
        return str(v)


class SelectedExercise(BaseModel):
    """Exercise reference inside a circuit workout_item."""
    id: str
    name: str

    @field_validator("id", mode="before")
    @classmethod
    def coerce_id(cls, v: Any) -> str:
        return str(v)


class WorkoutItem(BaseModel):
    """A single exercise entry within a workout.

    Key fields:
      name        — exercise name as written by the coach
      info        — coach's instructions (sets, reps, RPE, technique cues)
      result      — athlete's logged performance (free text)
      state       — "completed" | "missed" | "pending"
      is_circuit  — True when this item groups several exercises
      attachments — videos/photos uploaded by the athlete
      exercise_id — links to the exercise library (may be None)
    """
    id: int
    workout_id: int
    name: str
    info: Optional[str] = None
    result: Optional[str] = None
    state: str
    is_circuit: bool = False
    position: int
    exercise_id: Optional[int] = None
    selected_exercises: List[SelectedExercise] = []
    attachments: List[Attachment] = []
    created_at: Optional[datetime] = None

    @field_validator("attachments", mode="before")
    @classmethod
    def parse_attachments(cls, v: Any) -> List[dict]:
        if not isinstance(v, list):
            return []
        out = []
        for item in v:
            if isinstance(item, dict):
                url = item.get("attachmentUrl") or item.get("url") or ""
                out.append({"name": item.get("name"), "url": url, "mime_type": item.get("type")})
        return out


class Comment(BaseModel):
    id: int
    body: str
    workout_id: int
    created_at: Optional[datetime] = None
    # Flattened from {"type": "client"/"trainer", "id": 12345}
    commenter_type: str   # "client" | "trainer"
    commenter_id: int

    @field_validator("commenter_type", "commenter_id", mode="before")
    @classmethod
    def noop(cls, v: Any) -> Any:
        return v

    @classmethod
    def from_api(cls, data: dict) -> "Comment":
        commenter = data.get("commenter") or {}
        return cls(
            id=data["id"],
            body=data.get("body") or "",
            workout_id=data["workout_id"],
            created_at=data.get("created_at"),
            commenter_type=commenter.get("type", "unknown"),
            commenter_id=commenter.get("id", 0),
        )


class ExerciseOccurrence(BaseModel):
    """One instance of an exercise across the workout history."""
    workout_item_id: int
    workout_id: int
    workout_title: Optional[str] = None
    due: Optional[date] = None
    info: Optional[str] = None        # coach instructions
    result: Optional[str] = None      # athlete's logged performance
    state: str
    comments: List[Comment] = []


class ExerciseHistory(BaseModel):
    """All occurrences of a named exercise, sorted chronologically."""
    name: str
    video_url: Optional[str] = None   # from the exercise library
    occurrences: List[ExerciseOccurrence] = []


class Workout(BaseModel):
    id: int
    title: Optional[str] = None
    due: Optional[date] = None
    state: str   # "completed" | "missed" | "pending"
    warmup: Optional[str] = None
    cooldown: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    # Populated after joining with workout_items and comments arrays
    workout_items: List[WorkoutItem] = []
    comments: List[Comment] = []
