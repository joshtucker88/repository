# file-organizer

A zero-dependency command line tool that tidies up cluttered folders — your Desktop,
Downloads, or any other directory — by sorting files into category subfolders like
`Images`, `Documents`, `Audio`, `Video`, `Archives`, and `Code`.

```
Before                          After
------                          -----
Desktop/                        Desktop/
├── vacation.png                ├── Images/
├── report.pdf                  │   └── vacation.png
├── song.mp3                    ├── Documents/
├── backup.zip                  │   └── report.pdf
└── script.py                   ├── Audio/
                                │   └── song.mp3
                                ├── Archives/
                                │   └── backup.zip
                                └── Code/
                                    └── script.py
```

## Features

- **Works everywhere** — Windows, macOS, and Linux (honors XDG user dirs on Linux). Pure Python standard library, no dependencies.
- **Knows your folders** — use aliases like `desktop`, `downloads`, `documents`, `pictures`, `music`, `videos`, or `all` to organize every well-known folder at once. Any literal path works too.
- **Safe by design** — a `--dry-run` mode previews every move, name collisions get a ` (1)` suffix instead of overwriting, and every run is journaled so it can be undone.
- **Undo** — `file-organizer undo` reverts the most recent run, restoring files to where they were.
- **Watch mode** — keep a folder permanently tidy with a lightweight polling watcher.

## Installation

Requires Python 3.9+.

```bash
pip install .
```

Or run it straight from a checkout without installing:

```bash
python -m file_organizer --help
```

## Usage

```bash
# Preview what would happen to your Desktop (nothing is moved)
file-organizer organize desktop --dry-run

# Organize your Desktop
file-organizer organize desktop

# Organize Desktop and Downloads together
file-organizer organize desktop downloads

# Organize every well-known folder that exists on this machine
file-organizer organize all

# Organize any arbitrary folder
file-organizer organize ~/Projects/inbox

# Changed your mind? Put everything back
file-organizer undo desktop

# Keep Downloads tidy continuously (checks every 5 seconds, Ctrl+C to stop)
file-organizer watch downloads

# See which extensions map to which category
file-organizer categories
```

## Categories

| Category | Examples |
| --- | --- |
| Images | jpg, png, gif, webp, svg, heic, psd, raw |
| Documents | pdf, docx, txt, md, epub, rtf |
| Spreadsheets | xlsx, csv, ods, numbers |
| Presentations | pptx, key, odp |
| Audio | mp3, wav, flac, m4a, ogg |
| Video | mp4, mkv, mov, webm, avi |
| Archives | zip, rar, 7z, tar, gz, iso |
| Code | py, js, ts, html, css, json, sh |
| Executables | exe, msi, deb, apk, appimage |
| Fonts | ttf, otf, woff2 |
| Torrents | torrent |
| Other | everything else |

Run `file-organizer categories` for the complete list.

## How it works and what it won't touch

- Only **top-level regular files** are moved. Subdirectories (including previously
  created category folders), symlinks, and hidden dotfiles are left alone.
  Pass `--include-hidden` to organize dotfiles as well.
- Each executed run is appended to a small journal (`.file_organizer_undo.json`)
  inside the organized folder, which is what powers `undo`. Undoing removes the
  category folders it empties.
- Organizing is idempotent: running it twice in a row moves nothing the second time.

## Development

```bash
pip install pytest
python -m pytest tests/ -v
```

## License

MIT
