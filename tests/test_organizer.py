"""Tests for the core organizer logic and category mapping."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from file_organizer.categories import OTHER_CATEGORY, category_for
from file_organizer.organizer import UNDO_LOG_NAME, organize, undo


def make_files(folder: Path, names: list[str]) -> None:
    for name in names:
        (folder / name).write_text("x", encoding="utf-8")


class TestCategoryFor:
    def test_known_extensions(self):
        assert category_for("photo.JPG") == "Images"
        assert category_for("report.pdf") == "Documents"
        assert category_for("song.mp3") == "Audio"
        assert category_for("movie.mkv") == "Video"
        assert category_for("backup.tar") == "Archives"
        assert category_for("script.py") == "Code"

    def test_unknown_extension_goes_to_other(self):
        assert category_for("data.xyz123") == OTHER_CATEGORY

    def test_no_extension_goes_to_other(self):
        assert category_for("Makefile") == OTHER_CATEGORY

    def test_dotfile_goes_to_other(self):
        assert category_for(".bashrc") == OTHER_CATEGORY


class TestOrganize:
    def test_moves_files_into_category_folders(self, tmp_path: Path):
        make_files(tmp_path, ["a.jpg", "b.pdf", "c.mp3", "d.weird"])

        report = organize(tmp_path)

        assert report.moved_count == 4
        assert (tmp_path / "Images" / "a.jpg").is_file()
        assert (tmp_path / "Documents" / "b.pdf").is_file()
        assert (tmp_path / "Audio" / "c.mp3").is_file()
        assert (tmp_path / OTHER_CATEGORY / "d.weird").is_file()

    def test_dry_run_moves_nothing(self, tmp_path: Path):
        make_files(tmp_path, ["a.jpg", "b.pdf"])

        report = organize(tmp_path, dry_run=True)

        assert report.dry_run
        assert report.moved_count == 2
        assert (tmp_path / "a.jpg").is_file()
        assert not (tmp_path / "Images").exists()
        assert not (tmp_path / UNDO_LOG_NAME).exists()

    def test_skips_directories_and_hidden_files(self, tmp_path: Path):
        (tmp_path / "some_folder").mkdir()
        make_files(tmp_path / "some_folder", ["inside.jpg"])
        make_files(tmp_path, [".hidden.jpg", "visible.jpg"])

        report = organize(tmp_path)

        assert report.moved_count == 1
        assert (tmp_path / "some_folder" / "inside.jpg").is_file()
        assert (tmp_path / ".hidden.jpg").is_file()
        assert (tmp_path / "Images" / "visible.jpg").is_file()

    def test_include_hidden_flag(self, tmp_path: Path):
        make_files(tmp_path, [".hidden.jpg"])

        report = organize(tmp_path, include_hidden=True)

        assert report.moved_count == 1
        assert (tmp_path / "Images" / ".hidden.jpg").is_file()

    def test_name_collision_gets_numbered_suffix(self, tmp_path: Path):
        (tmp_path / "Images").mkdir()
        (tmp_path / "Images" / "a.jpg").write_text("old", encoding="utf-8")
        make_files(tmp_path, ["a.jpg"])

        organize(tmp_path)

        assert (tmp_path / "Images" / "a.jpg").read_text(encoding="utf-8") == "old"
        assert (tmp_path / "Images" / "a (1).jpg").is_file()

    def test_idempotent_second_run_moves_nothing(self, tmp_path: Path):
        make_files(tmp_path, ["a.jpg"])
        organize(tmp_path)

        report = organize(tmp_path)

        assert report.moved_count == 0

    def test_rejects_missing_directory(self, tmp_path: Path):
        with pytest.raises(NotADirectoryError):
            organize(tmp_path / "does-not-exist")


class TestUndo:
    def test_undo_restores_files(self, tmp_path: Path):
        make_files(tmp_path, ["a.jpg", "b.pdf"])
        organize(tmp_path)

        reverted = undo(tmp_path)

        assert len(reverted) == 2
        assert (tmp_path / "a.jpg").is_file()
        assert (tmp_path / "b.pdf").is_file()
        assert not (tmp_path / "Images").exists()  # emptied folder removed
        assert not (tmp_path / UNDO_LOG_NAME).exists()

    def test_undo_without_history_raises(self, tmp_path: Path):
        with pytest.raises(FileNotFoundError):
            undo(tmp_path)

    def test_undo_only_reverts_last_run(self, tmp_path: Path):
        make_files(tmp_path, ["a.jpg"])
        organize(tmp_path)
        make_files(tmp_path, ["b.pdf"])
        organize(tmp_path)

        undo(tmp_path)

        assert (tmp_path / "b.pdf").is_file()  # last run reverted
        assert (tmp_path / "Images" / "a.jpg").is_file()  # first run intact

        undo(tmp_path)
        assert (tmp_path / "a.jpg").is_file()

    def test_undo_skips_files_deleted_after_organize(self, tmp_path: Path):
        make_files(tmp_path, ["a.jpg", "b.pdf"])
        organize(tmp_path)
        (tmp_path / "Images" / "a.jpg").unlink()

        reverted = undo(tmp_path)

        assert len(reverted) == 1
        assert (tmp_path / "b.pdf").is_file()

    def test_undo_log_is_valid_json(self, tmp_path: Path):
        make_files(tmp_path, ["a.jpg"])
        organize(tmp_path)

        history = json.loads((tmp_path / UNDO_LOG_NAME).read_text(encoding="utf-8"))

        assert len(history) == 1
        assert history[0]["moves"][0]["source"].endswith("a.jpg")
