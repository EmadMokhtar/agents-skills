#!/usr/bin/env python3
"""Preview or safely create the next Tech Spresso episode directory.

No shell commands, external dependencies, or network access required.
The local registry is maintained outside the public skills repository.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

EPISODE = re.compile(r"S(\d+)E(\d+)", re.I)
MISPLACED_ID = re.compile(r"(?<![a-z0-9])S\d+E\d+", re.I)
SEASON = re.compile(r"Season[-_ ]*(\d+)", re.I)
SAFE_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REGISTRY = "episodes.json"
FILES = ("brief.md", "research.md", "storyline.md", "cue-cards.md", "publishing.md")
DIRS = ("source", "audio", "artwork", "video", "exports")


def visible(folder: Path) -> list[Path]:
    """List a folder without hidden files such as .DS_Store."""
    return sorted(entry for entry in folder.iterdir() if not entry.name.startswith("."))


def season_folders(root: Path) -> list[tuple[int, Path]]:
    """Find the season folders in the root. Links to folders count too."""
    found = []
    for entry in visible(root):
        match = SEASON.match(entry.name)
        if match and entry.is_dir():
            found.append((int(match[1]), entry))
        elif match and (entry.is_symlink() or SEASON.fullmatch(entry.name)):
            raise ValueError(f"Cannot open '{entry.name}' as a folder. Is its drive connected?")
    return found


def folder_ids(folder: Path) -> set[tuple[int, int]]:
    """Read the episode IDs of the folders directly inside one folder."""
    used = set()
    for entry in visible(folder):
        broken_link = entry.is_symlink() and not entry.exists()
        if SEASON.match(entry.name) or not (entry.is_dir() or broken_link):
            continue
        if match := EPISODE.match(entry.name):
            used.add((int(match[1]), int(match[2])))
        elif MISPLACED_ID.search(entry.name):
            raise ValueError(
                f"'{entry.name}' has an episode ID that is not at the start of its name. "
                "Rename the folder or move it."
            )
    return used


def registry_ids(root: Path) -> set[tuple[int, int]]:
    """Read the reserved IDs. Stop on any entry that cannot be read."""
    registry = root / REGISTRY
    if not os.path.lexists(registry):
        return set()
    try:
        data = json.loads(registry.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"{REGISTRY} is not valid JSON: {error}") from error
    entries = data.get("episodes") if isinstance(data, dict) else data
    if not isinstance(entries, list):
        raise ValueError(f'{REGISTRY} must be a list, or an object with an "episodes" list.')
    used = set()
    for entry in entries:
        value = entry.get("id") if isinstance(entry, dict) else entry
        match = EPISODE.fullmatch(value) if isinstance(value, str) else None
        if not match:
            shown = json.dumps(entry, ensure_ascii=False)
            raise ValueError(
                f"Cannot read this entry in {REGISTRY}: {shown}. "
                'Use "S01E06" or {"id": "S01E06"}.'
            )
        used.add((int(match[1]), int(match[2])))
    return used


def used_ids(root: Path) -> set[tuple[int, int]]:
    used = folder_ids(root) | registry_ids(root)
    for season, folder in season_folders(root):
        used.add((season, 0))
        used |= folder_ids(folder)
    return used


def choices(root: Path) -> list[str]:
    used = used_ids(root)
    if not used:
        known = ("brand", REGISTRY)
        unknown = [entry.name for entry in visible(root) if entry.name.lower() not in known]
        if unknown:
            raise ValueError(
                f"No recognized episode IDs, but the folder holds: {', '.join(unknown)}. "
                "Check the production folder."
            )
        return ["S01E01"]
    season, episode = max(used)
    return [f"S{season:02}E{episode + 1:02}", f"S{season + 1:02}E01"]


def season_folder(root: Path, season: int) -> Path:
    """Return the existing folder of a season, or the path for a new one."""
    folders = [folder for number, folder in season_folders(root) if number == season]
    folders = [folder for folder in folders if SEASON.fullmatch(folder.name)] or folders
    if len(folders) > 1:
        names = ", ".join(folder.name for folder in folders)
        raise ValueError(f"Season {season} has more than one folder: {names}. Merge them first.")
    return folders[0] if folders else root / f"Season-{season:02}"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--slug", default="episode")
    p.add_argument("--create", metavar="ID", help="Create only the approved preview ID")
    args = p.parse_args()
    root = args.root.expanduser().resolve()
    if not root.is_dir():
        p.error("Select an existing production folder.")
    try:
        options = choices(root)
    except (OSError, ValueError) as error:
        p.error(str(error))
    if not args.create:
        print("Current season:", options[0])
        if len(options) > 1:
            print("New season:", options[1])
        return
    episode_id = args.create.upper()
    if episode_id not in options:
        p.error("Invalid or stale choice. Preview again.")
    if not SAFE_SLUG.fullmatch(args.slug):
        p.error("--slug must be lowercase letters/numbers separated by dashes")
    season = int(episode_id.split("E")[0][1:])
    try:
        episode_dir = season_folder(root, season) / f"{episode_id}-{args.slug}"
        episode_dir.mkdir(parents=True, exist_ok=False)
    except (OSError, ValueError) as error:
        p.error(str(error))
    for dirname in DIRS:
        (episode_dir / dirname).mkdir()
    for name in FILES:
        heading = f"# {episode_id} — {name.removesuffix('.md')}\n"
        (episode_dir / name).write_text(heading, encoding="utf-8")
    print("Created the episode folder and its templates:", episode_dir)


if __name__ == "__main__":
    main()
