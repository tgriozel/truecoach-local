#!/usr/bin/env python3
"""
TrueCoach history scraper.

Usage:
    cp .env.example .env        # fill in your credentials
    pip install -r requirements.txt
    python main.py
"""

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from config import OUTPUT_DIR
from scraper.auth import login
from scraper.client import (
    get_client_id,
    iter_completed_workouts,
    iter_exercise_histories,
    iter_missed_workouts,
)
from scraper.exporter import export

console = Console()


def main() -> None:
    console.print("[bold]TrueCoach scraper[/bold]")

    console.print("Authenticating…")
    session, user_id = login()
    console.print(f"[green]Authenticated.[/green] (user_id={user_id})")

    console.print("Resolving client ID…")
    client_id = get_client_id(session, user_id)
    console.print(f"Client ID: [bold]{client_id}[/bold]")

    workouts = []

    with Progress(SpinnerColumn(), TextColumn("{task.description}"), console=console) as progress:
        t = progress.add_task("Fetching completed workouts…")
        for w in iter_completed_workouts(session, client_id):
            workouts.append(w)
            progress.update(t, description=f"Fetching completed workouts… ({len(workouts)})")
        progress.update(t, description=f"[green]✓[/green] {len(workouts)} completed workouts")

        missed = []
        t2 = progress.add_task("Fetching missed workouts…")
        for w in iter_missed_workouts(session, client_id):
            missed.append(w)
            progress.update(t2, description=f"Fetching missed workouts… ({len(missed)})")
        progress.update(t2, description=f"[green]✓[/green] {len(missed)} missed workouts")
        workouts.extend(missed)

        # Extract unique real exercise names (skip circuit block headers)
        exercise_names = sorted(set(
            item.name.strip()
            for w in workouts
            for item in w.workout_items
            if item.name.strip() and not item.is_circuit
        ))
        console.print(f"Found [bold]{len(exercise_names)}[/bold] unique exercises to fetch history for.")

        histories = []
        t3 = progress.add_task(f"Fetching exercise histories… (0/{len(exercise_names)})")
        for h in iter_exercise_histories(session, client_id, exercise_names):
            histories.append(h)
            progress.update(t3, description=(
                f"Fetching exercise histories… ({len(histories)}/{len(exercise_names)})"
            ))
        progress.update(t3, description=f"[green]✓[/green] {len(histories)} exercise histories")

    total_comments = sum(len(w.comments) for w in workouts)
    total_items = sum(len(w.workout_items) for w in workouts)
    console.print(
        f"\nTotal: [bold]{len(workouts)}[/bold] workouts "
        f"— [bold]{total_items}[/bold] exercise entries, "
        f"[bold]{total_comments}[/bold] comments."
    )

    console.print(f"Exporting to [bold]{OUTPUT_DIR}/[/bold]…")
    export(workouts, histories, OUTPUT_DIR)
    console.print(f"[green]Done.[/green] Files written to [bold]{OUTPUT_DIR}/[/bold]")


if __name__ == "__main__":
    main()
