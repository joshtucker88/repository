"""Core logic: scan a folder, move files into category subfolders, and undo."""

from __future__ import annotations

import json
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from .categories import CATEGORIES, OTHER_CATEGORY, category_for

# Name of the per-folder journal that makes `undo` possible.
UNDO_LOG_NAME = ".file_organizer_undo.json"

# Names we must never move: our own category folders and the undo journal.
_PROTECTED_NAMES = set(CATEGORIES) | {OTHER_CATEGORY, UNDO_LOG_NAME}


@dataclass(frozen=True)
class Move:
    """A single planned (or executed) file move."""

    source: Path
    destination: Path

    @property
    def category(self) -> str:
        return self.destination.parent.name


@dataclass
class Report:
    """Outcome of an organize run."""

    folder: Path
    moves: list[Move]
    skipped: list[Path]
    dry_run: bool

    @property
    def moved_count(self) -> int:
        return len(self.moves)


def _unique_destination(destination: Path) -> Path:
    """Return *destination*, or a ' (N)' suffixed variant if it already exists."""
    if not destination.exists():
        return destination
    stem, suffix = destination.stem, destination.suffix
    for counter in range(1, 10_000):
        candidate = destination.with_name(f"{stem} ({counter}){suffix}")
        if not candidate.exists():
            return candidate
    raise FileExistsError(f"Could not find a free name for {destination}")


def plan_moves(folder: Path, include_hidden: bool = False) -> tuple[list[Move], list[Path]]:
    """Compute the moves needed to organize *folder* without touching anything.

    Returns (moves, skipped). Only top-level regular files are considered;
    existing directories (including previous category folders) are left alone.
    """
    moves: list[Move] = []
    skipped: list[Path] = []

    for entry in sorted(folder.iterdir()):
        if entry.name in _PROTECTED_NAMES:
            continue
        if entry.is_dir() or entry.is_symlink():
            skipped.append(entry)
            continue
        if entry.name.startswith(".") and not include_hidden:
            skipped.append(entry)
            continue

        category = category_for(entry.name)
        destination = folder / category / entry.name
        moves.append(Move(source=entry, destination=destination))

    return moves, skipped


def organize(folder: Path, dry_run: bool = False, include_hidden: bool = False) -> Report:
    """Organize *folder* by moving each top-level file into its category subfolder.

    When *dry_run* is true, nothing is moved; the report shows what would happen.
    Executed moves are appended to a journal file so they can be undone later.
    """
    folder = folder.expanduser().resolve()
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a directory: {folder}")

    planned, skipped = plan_moves(folder, include_hidden=include_hidden)

    if dry_run:
        return Report(folder=folder, moves=planned, skipped=skipped, dry_run=True)

    executed: list[Move] = []
    for move in planned:
        move.destination.parent.mkdir(exist_ok=True)
        final_destination = _unique_destination(move.destination)
        shutil.move(str(move.source), str(final_destination))
        executed.append(Move(source=move.source, destination=final_destination))

    if executed:
        _append_undo_log(folder, executed)

    return Report(folder=folder, moves=executed, skipped=skipped, dry_run=False)


def _append_undo_log(folder: Path, moves: list[Move]) -> None:
    log_path = folder / UNDO_LOG_NAME
    history: list[dict] = []
    if log_path.exists():
        try:
            history = json.loads(log_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            history = []
    history.append(
        {
            "timestamp": time.time(),
            "moves": [
                {"source": str(m.source), "destination": str(m.destination)}
                for m in moves
            ],
        }
    )
    log_path.write_text(json.dumps(history, indent=2), encoding="utf-8")


def undo(folder: Path) -> list[Move]:
    """Revert the most recent organize run recorded in *folder*'s journal.

    Returns the list of moves that were reverted. Raises FileNotFoundError if
    there is no journal (nothing to undo).
    """
    folder = folder.expanduser().resolve()
    log_path = folder / UNDO_LOG_NAME
    if not log_path.exists():
        raise FileNotFoundError(f"No undo history in {folder}")

    history = json.loads(log_path.read_text(encoding="utf-8"))
    if not history:
        raise FileNotFoundError(f"No undo history in {folder}")

    last_run = history.pop()
    reverted: list[Move] = []
    for entry in last_run["moves"]:
        source = Path(entry["source"])
        destination = Path(entry["destination"])
        if not destination.exists():
            continue  # the file was deleted or moved since; skip it
        restore_to = _unique_destination(source)
        shutil.move(str(destination), str(restore_to))
        reverted.append(Move(source=destination, destination=restore_to))
        # Remove the category folder if the undo emptied it.
        try:
            destination.parent.rmdir()
        except OSError:
            pass

    if history:
        log_path.write_text(json.dumps(history, indent=2), encoding="utf-8")
    else:
        log_path.unlink()

    return reverted
