"""Command line interface for file-organizer."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from . import __version__
from .categories import CATEGORIES, OTHER_CATEGORY
from .locations import WELL_KNOWN, all_well_known_existing, resolve_alias
from .organizer import Report, organize, undo


def _resolve_targets(targets: list[str]) -> list[Path]:
    """Expand target aliases ('desktop', 'all', literal paths) into folder paths."""
    if not targets:
        targets = ["desktop"]

    paths: list[Path] = []
    for target in targets:
        if target.lower() == "all":
            for path in all_well_known_existing():
                if path not in paths:
                    paths.append(path)
        else:
            path = resolve_alias(target)
            if path not in paths:
                paths.append(path)
    return paths


def _print_report(report: Report) -> None:
    verb = "Would move" if report.dry_run else "Moved"
    print(f"\n{report.folder}")
    if not report.moves:
        print("  Nothing to organize.")
        return
    for move in report.moves:
        print(f"  {verb} {move.source.name}  ->  {move.category}/{move.destination.name}")
    print(f"  {verb.lower().capitalize()} {report.moved_count} file(s).")


def _cmd_organize(args: argparse.Namespace) -> int:
    exit_code = 0
    for folder in _resolve_targets(args.targets):
        if not folder.is_dir():
            print(f"\n{folder}\n  Skipping: not a directory.", file=sys.stderr)
            exit_code = 1
            continue
        report = organize(folder, dry_run=args.dry_run, include_hidden=args.include_hidden)
        _print_report(report)
    return exit_code


def _cmd_undo(args: argparse.Namespace) -> int:
    exit_code = 0
    for folder in _resolve_targets(args.targets):
        print(f"\n{folder}")
        try:
            reverted = undo(folder)
        except FileNotFoundError:
            print("  Nothing to undo.")
            continue
        except NotADirectoryError:
            print("  Skipping: not a directory.", file=sys.stderr)
            exit_code = 1
            continue
        for move in reverted:
            print(f"  Restored {move.source.name}  ->  {move.destination}")
        print(f"  Restored {len(reverted)} file(s).")
    return exit_code


def _cmd_watch(args: argparse.Namespace) -> int:
    folders = [f for f in _resolve_targets(args.targets) if f.is_dir()]
    if not folders:
        print("No valid folders to watch.", file=sys.stderr)
        return 1

    print(f"Watching {len(folders)} folder(s) every {args.interval}s (Ctrl+C to stop):")
    for folder in folders:
        print(f"  {folder}")

    try:
        while True:
            for folder in folders:
                report = organize(folder, include_hidden=args.include_hidden)
                if report.moves:
                    _print_report(report)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")
    return 0


def _cmd_categories(_args: argparse.Namespace) -> int:
    for category in sorted(CATEGORIES):
        extensions = ", ".join(sorted(CATEGORIES[category]))
        print(f"{category}: {extensions}")
    print(f"{OTHER_CATEGORY}: everything else")
    return 0


def _add_target_argument(parser: argparse.ArgumentParser) -> None:
    aliases = ", ".join(WELL_KNOWN)
    parser.add_argument(
        "targets",
        nargs="*",
        help=f"folders to process: an alias ({aliases}), 'all', or any path. "
        "Defaults to 'desktop'.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="file-organizer",
        description="Sort cluttered folders (Desktop, Downloads, ...) into tidy "
        "category subfolders like Images, Documents, and Video.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command")

    p_organize = subparsers.add_parser("organize", help="organize one or more folders")
    _add_target_argument(p_organize)
    p_organize.add_argument(
        "-n", "--dry-run", action="store_true",
        help="show what would be moved without moving anything",
    )
    p_organize.add_argument(
        "--include-hidden", action="store_true",
        help="also organize hidden (dot) files",
    )
    p_organize.set_defaults(func=_cmd_organize)

    p_undo = subparsers.add_parser("undo", help="revert the last organize run")
    _add_target_argument(p_undo)
    p_undo.set_defaults(func=_cmd_undo)

    p_watch = subparsers.add_parser(
        "watch", help="keep folders organized continuously (polling)"
    )
    _add_target_argument(p_watch)
    p_watch.add_argument(
        "-i", "--interval", type=float, default=5.0,
        help="seconds between scans (default: 5)",
    )
    p_watch.add_argument(
        "--include-hidden", action="store_true",
        help="also organize hidden (dot) files",
    )
    p_watch.set_defaults(func=_cmd_watch)

    p_categories = subparsers.add_parser(
        "categories", help="list categories and their file extensions"
    )
    p_categories.set_defaults(func=_cmd_categories)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
