# Podcast production

A repeatable production process for [Tech Spresso with Emad](https://github.com/EmadMokhtar/agents-skills): Egyptian-Arabic voice brain dump → episode brief → verified research → storyline → RTL HTML cue cards → recording/editing → podcast cover and YouTube visuals → publishing checklist.

The creator supplies the stories and final editorial approval. The agent structures, checks, and formats the material without replacing the creator's natural Egyptian-Arabic delivery.

## Episode numbering

Run `python scripts/next_episode.py --root "/path/to/TechSpresso"` to preview both choices. The script scans S01E05-style episode folders and optional episodes.json entries numerically. Choose the next episode in the latest season or episode one in a new season. Append `--create ID --slug my-topic` with the approved ID. Use the same up-to-date production folder on each laptop.

The reusable skill belongs in this repository; **raw recordings and episode assets do not**.

See [installation instructions](https://emadmokhtar.github.io/agents-skills/install/) and [repository conventions](https://github.com/EmadMokhtar/agents-skills/blob/main/AGENTS.md).
