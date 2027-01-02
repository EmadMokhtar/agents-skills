import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "plugins/emad-podcast/skills/podcast-production/scripts/next_episode.py"
)


def run_preview(root, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def assert_clear_error(result, *words):
    """The script must stop with a message, not with a traceback."""
    assert result.returncode == 2, result.stdout
    assert "Traceback" not in result.stderr
    for word in words:
        assert word in result.stderr


def test_choose_season(tmp_path):
    (tmp_path / "Season-01/S01E05-topic").mkdir(parents=True)
    preview = run_preview(tmp_path)
    assert "S01E06" in preview.stdout and "S02E01" in preview.stdout
    assert not (tmp_path / "Season-02").exists()
    assert run_preview(tmp_path, "--create", "S02E01").returncode == 0
    assert "S02E02" in run_preview(tmp_path).stdout
    assert run_preview(tmp_path, "--create", "S02E01").returncode != 0


def test_numeric_order(tmp_path):
    for name in ["S01E99", "S2E9", "S2E10", "S2E10-copy"]:
        (tmp_path / name).mkdir()
    assert "S02E11" in run_preview(tmp_path).stdout
    (tmp_path / "episodes.json").write_text('["S02E99"]', encoding="utf-8")
    assert "S02E100" in run_preview(tmp_path).stdout


def test_first_episode(tmp_path):
    assert "S01E01" in run_preview(tmp_path).stdout
    (tmp_path / "unknown").mkdir()
    assert_clear_error(run_preview(tmp_path), "unknown")


def test_first_episode_with_only_known_extras(tmp_path):
    (tmp_path / "brand").mkdir()
    (tmp_path / ".DS_Store").touch()
    (tmp_path / "episodes.json").write_text("[]", encoding="utf-8")
    assert "S01E01" in run_preview(tmp_path).stdout
    assert run_preview(tmp_path, "--create", "S01E01").returncode == 0


@pytest.mark.parametrize(
    "registry",
    [
        ["S01E06"],
        [{"id": "s01e06", "title": "Agents"}],
        {"episodes": ["S01E06"]},
        {"episodes": [{"id": "S01E06"}]},
    ],
)
def test_registry_reserves_a_number(tmp_path, registry):
    (tmp_path / "Season-01/S01E05-topic").mkdir(parents=True)
    (tmp_path / "episodes.json").write_text(json.dumps(registry), encoding="utf-8")
    assert "S01E07" in run_preview(tmp_path).stdout


@pytest.mark.parametrize(
    "registry",
    [
        '["S01E06-agents"]',
        '{"S01E06": {}}',
        '{"episodes": {"S01E06": {}}}',
        '[{"episode_id": "S01E06"}]',
        '[{"id": null}]',
        "[5]",
        "7",
        "null",
        "",
        "not json",
    ],
)
def test_unreadable_registry_stops(tmp_path, registry):
    (tmp_path / "Season-01/S01E05-topic").mkdir(parents=True)
    (tmp_path / "episodes.json").write_text(registry, encoding="utf-8")
    assert_clear_error(run_preview(tmp_path), "episodes.json")


def test_registry_link_to_a_missing_file_stops(tmp_path):
    (tmp_path / "Season-01/S01E05-topic").mkdir(parents=True)
    (tmp_path / "episodes.json").symlink_to(tmp_path / "missing.json")
    assert_clear_error(run_preview(tmp_path), "episodes.json")


def test_unrelated_folders_do_not_change_the_number(tmp_path):
    (tmp_path / "Season-01/S01E05-topic/video/reference-s12e03-style").mkdir(parents=True)
    (tmp_path / "Season-01/S01E05-topic/video/S12E03").mkdir(parents=True)
    (tmp_path / ".Trashes/501/S09E01").mkdir(parents=True)
    (tmp_path / "brand/S08E01-old-cover").mkdir(parents=True)
    assert "S01E06" in run_preview(tmp_path).stdout


@pytest.mark.parametrize("parent", ["", "Season-01"])
def test_id_in_the_middle_of_an_episode_folder_name_stops(tmp_path, parent):
    (tmp_path / "Season-01/S01E05-topic").mkdir(parents=True)
    (tmp_path / parent / "Tech Spresso S01E06").mkdir()
    assert_clear_error(run_preview(tmp_path), "Tech Spresso S01E06")


@pytest.mark.parametrize("name", ["Season 1", "Season_1", "season1", "Season 1 - Basics"])
def test_create_reuses_the_existing_season_folder(tmp_path, name):
    (tmp_path / name / "S01E05-topic").mkdir(parents=True)
    assert run_preview(tmp_path, "--create", "S01E06", "--slug", "next").returncode == 0
    assert (tmp_path / name / "S01E06-next/brief.md").is_file()
    assert [entry.name for entry in tmp_path.iterdir()] == [name]


def test_create_stops_when_a_season_has_two_folders(tmp_path):
    (tmp_path / "Season 1/S01E05-topic").mkdir(parents=True)
    (tmp_path / "Season-01/S01E06-topic").mkdir(parents=True)
    assert "S01E07" in run_preview(tmp_path).stdout
    assert_clear_error(run_preview(tmp_path, "--create", "S01E07"), "Season 1", "Season-01")
    assert run_preview(tmp_path, "--create", "S02E01").returncode == 0


def test_linked_season_folder_is_counted(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    drive = tmp_path / "drive"
    (drive / "S01E05-topic").mkdir(parents=True)
    (root / "Season-01").symlink_to(drive, target_is_directory=True)
    assert "S01E06" in run_preview(root).stdout
    assert run_preview(root, "--create", "S01E01").returncode != 0
    assert run_preview(root, "--create", "S01E06", "--slug", "next").returncode == 0
    assert (drive / "S01E06-next").is_dir()


def test_season_link_to_a_missing_drive_stops(tmp_path):
    (tmp_path / "S01E01-topic").mkdir()
    (tmp_path / "Season-02").symlink_to(tmp_path / "missing", target_is_directory=True)
    assert_clear_error(run_preview(tmp_path), "Season-02")


def test_create_prints_the_new_folder(tmp_path):
    result = run_preview(tmp_path, "--create", "S01E01", "--slug", "topic")
    assert str(tmp_path.resolve() / "Season-01/S01E01-topic") in result.stdout
