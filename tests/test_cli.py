"""Tests for the command line interface."""

from __future__ import annotations

from pathlib import Path

from file_organizer.cli import main


def make_files(folder: Path, names: list[str]) -> None:
    for name in names:
        (folder / name).write_text("x", encoding="utf-8")


def test_organize_path_target(tmp_path: Path, capsys):
    make_files(tmp_path, ["a.jpg", "b.pdf"])

    exit_code = main(["organize", str(tmp_path)])

    assert exit_code == 0
    assert (tmp_path / "Images" / "a.jpg").is_file()
    assert "Moved 2 file(s)" in capsys.readouterr().out


def test_organize_dry_run(tmp_path: Path, capsys):
    make_files(tmp_path, ["a.jpg"])

    exit_code = main(["organize", "--dry-run", str(tmp_path)])

    assert exit_code == 0
    assert (tmp_path / "a.jpg").is_file()
    assert "Would move" in capsys.readouterr().out


def test_organize_multiple_targets(tmp_path: Path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    make_files(first, ["a.jpg"])
    make_files(second, ["b.pdf"])

    exit_code = main(["organize", str(first), str(second)])

    assert exit_code == 0
    assert (first / "Images" / "a.jpg").is_file()
    assert (second / "Documents" / "b.pdf").is_file()


def test_organize_missing_folder_fails(tmp_path: Path):
    exit_code = main(["organize", str(tmp_path / "nope")])
    assert exit_code == 1


def test_undo_command(tmp_path: Path, capsys):
    make_files(tmp_path, ["a.jpg"])
    main(["organize", str(tmp_path)])

    exit_code = main(["undo", str(tmp_path)])

    assert exit_code == 0
    assert (tmp_path / "a.jpg").is_file()
    assert "Restored 1 file(s)" in capsys.readouterr().out


def test_undo_without_history_is_graceful(tmp_path: Path, capsys):
    exit_code = main(["undo", str(tmp_path)])

    assert exit_code == 0
    assert "Nothing to undo" in capsys.readouterr().out


def test_categories_command(capsys):
    exit_code = main(["categories"])

    out = capsys.readouterr().out
    assert exit_code == 0
    assert "Images" in out
    assert "Other: everything else" in out


def test_desktop_alias_resolves_to_home_desktop(tmp_path: Path, monkeypatch, capsys):
    fake_home = tmp_path / "home"
    desktop = fake_home / "Desktop"
    desktop.mkdir(parents=True)
    make_files(desktop, ["a.jpg"])
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(fake_home / ".config"))

    exit_code = main(["organize", "desktop"])

    assert exit_code == 0
    assert (desktop / "Images" / "a.jpg").is_file()


def test_all_alias_organizes_every_existing_well_known_folder(tmp_path: Path, monkeypatch):
    fake_home = tmp_path / "home"
    desktop = fake_home / "Desktop"
    downloads = fake_home / "Downloads"
    desktop.mkdir(parents=True)
    downloads.mkdir(parents=True)
    make_files(desktop, ["a.jpg"])
    make_files(downloads, ["b.zip"])
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(fake_home / ".config"))

    exit_code = main(["organize", "all"])

    assert exit_code == 0
    assert (desktop / "Images" / "a.jpg").is_file()
    assert (downloads / "Archives" / "b.zip").is_file()


def test_no_command_prints_help(capsys):
    exit_code = main([])

    assert exit_code == 0
    assert "usage:" in capsys.readouterr().out
