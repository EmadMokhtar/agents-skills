import subprocess
import sys
from pathlib import Path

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
    assert run_preview(tmp_path).returncode != 0
