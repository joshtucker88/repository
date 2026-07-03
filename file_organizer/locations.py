"""Resolve well-known user folders (Desktop, Downloads, ...) across platforms."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

# Folder alias -> (XDG key, default name). The default name works on
# Windows, macOS, and most English-locale Linux setups.
WELL_KNOWN: dict[str, tuple[str, str]] = {
    "desktop": ("XDG_DESKTOP_DIR", "Desktop"),
    "downloads": ("XDG_DOWNLOAD_DIR", "Downloads"),
    "documents": ("XDG_DOCUMENTS_DIR", "Documents"),
    "pictures": ("XDG_PICTURES_DIR", "Pictures"),
    "music": ("XDG_MUSIC_DIR", "Music"),
    "videos": ("XDG_VIDEOS_DIR", "Videos"),
}


def _xdg_user_dir(key: str) -> Path | None:
    """Look up an XDG user dir from ~/.config/user-dirs.dirs (Linux only)."""
    if sys.platform in ("win32", "darwin"):
        return None
    config = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser()
    dirs_file = config / "user-dirs.dirs"
    if not dirs_file.is_file():
        return None
    try:
        content = dirs_file.read_text(encoding="utf-8")
    except OSError:
        return None
    match = re.search(rf'^{key}="?([^"\n]+)"?$', content, re.MULTILINE)
    if not match:
        return None
    value = match.group(1).replace("$HOME", str(Path.home()))
    return Path(value)


def resolve_alias(alias: str) -> Path:
    """Resolve a folder alias like 'desktop' to an absolute path.

    Anything that is not a known alias is treated as a literal path.
    """
    key = alias.lower()
    if key in WELL_KNOWN:
        xdg_key, default_name = WELL_KNOWN[key]
        xdg_path = _xdg_user_dir(xdg_key)
        if xdg_path is not None and xdg_path.is_dir():
            return xdg_path
        return Path.home() / default_name
    return Path(alias).expanduser()


def all_well_known_existing() -> list[Path]:
    """Return the well-known folders that actually exist on this machine."""
    paths: list[Path] = []
    for alias in WELL_KNOWN:
        path = resolve_alias(alias)
        if path.is_dir() and path not in paths:
            paths.append(path)
    return paths
