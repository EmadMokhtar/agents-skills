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

ID = re.compile(r"S(\d+)E(\d+)", re.I)
SAFE_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FILES = ("brief.md", "research.md", "storyline.md", "cue-cards.md", "publishing.md")
DIRS = ("source", "audio", "artwork", "video", "exports")


def raise_error(error: OSError) -> None:
    raise error


def used_ids(root: Path) -> set[tuple[int, int]]:
    used: set[tuple[int, int]] = set()
    for _, dirs, _ in os.walk(root, onerror=raise_error):
        for name in dirs:
            match = ID.search(name)
            if match:
                used.add((int(match[1]), int(match[2])))
            elif season := re.fullmatch(r"Season[-_ ]*(\d+)", name, re.I):
                used.add((int(season[1]), 0))
    registry = root / "episodes.json"
    if registry.exists():
        data = json.loads(registry.read_text(encoding="utf-8"))
        entries = data if isinstance(data, list) else data.get("episodes", [])
        for item in entries:
            match = ID.fullmatch(item if isinstance(item, str) else item.get("id", ""))
            if match:
                used.add(tuple(map(int, match.groups())))
    return used


def choices(root: Path) -> list[str]:
    used = used_ids(root)
    if not used:
        if any(root.iterdir()):
            raise ValueError("No recognized episode IDs. Check the production folder.")
        return ["S01E01"]
    season, episode = max(used)
    return [f"S{season:02}E{episode + 1:02}", f"S{season + 1:02}E01"]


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
    season = episode_id.split("E")[0][1:]
    episode_dir = root / f"Season-{season}" / f"{episode_id}-{args.slug}"
    episode_dir.mkdir(parents=True, exist_ok=False)
    for dirname in DIRS:
        (episode_dir / dirname).mkdir()
    for name in FILES:
        heading = f"# {episode_id} — {name.removesuffix('.md')}\n"
        (episode_dir / name).write_text(heading, encoding="utf-8")
    print("Created directory and production templates.")


if __name__ == "__main__":
    main()
