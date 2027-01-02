# Podcast production

A repeatable production process for the **Tech Spresso with Emad** podcast: Egyptian-Arabic voice brain dump → episode brief → verified research → storyline → RTL HTML cue cards → recording/editing → podcast cover and YouTube visuals → publishing checklist.

The creator supplies the stories and final editorial approval. The agent structures, checks, and formats the material without replacing the creator's natural Egyptian-Arabic delivery.

## Episode numbering

Run `python3 <skill dir>/scripts/next_episode.py --root "/path/to/TechSpresso"` to preview both choices. `<skill dir>` is the folder that holds the skill's `SKILL.md`. The script needs Python 3.9 or later. It reads the S01E05-style folders in the root and in the `Season-*` folders, and the optional `episodes.json`, in numeric order. Choose the next episode in the latest season or episode one in a new season. Append `--create ID --slug my-topic` with the approved ID; the script prints the path of the new folder. Use the same up-to-date production folder on each laptop.

`episodes.json` reserves numbers that have no folder yet. It is a list, or an object with an `episodes` list. Each entry is an ID, or an object with an `id`:

```json
["S01E06", {"id": "S01E07", "title": "Agents"}]
```

The script stops with an error when it cannot read an entry, a season folder or an episode folder's name. It does not guess a number.

The reusable skill belongs in this repository; **raw recordings and episode assets do not**.

See [installation instructions](https://emadmokhtar.github.io/agents-skills/install/) and [repository conventions](https://github.com/EmadMokhtar/agents-skills/blob/main/AGENTS.md).
