---
name: podcast-production
description: Create and manage Tech Spresso podcast episodes end to end, beginning with an Egyptian-Arabic voice brain dump and progressing through research, storyline, cue cards, GarageBand/DaVinci production, episode artwork, YouTube motion graphics, and publishing prep. Use when starting, preparing, organizing, reviewing, or publishing a podcast episode.
license: MIT
---

# Podcast production

## Trigger

Use this skill whenever the creator says they have a new episode idea, starts a voice brain dump, requests episode preparation, wants a cue-card presentation, or needs publication assets for **Tech Spresso with Emad**.

`<skill dir>` is the folder that holds this SKILL.md. Run the bundled script with `python3 <skill dir>/scripts/next_episode.py`, from any folder.

## Core principles

- Speak Egyptian Arabic naturally with the creator; do not turn their ideas into formal Modern Standard Arabic or force a word-for-word script.
- Preserve their voice and real examples. Distinguish source material, research, and creative suggestions.
- Prefer **storyline and cue cards** over a fully scripted monologue. Include enough detail to jog their memory.
- Never invent speech/audio timing, quotes, citations, output files, or tool capabilities. If direct audio transcription isn't possible, request a timecoded transcript, preferably in SRT/VTT.
- Respect the Tech Spresso logo as the definitive brand reference. Use its navy/blue/coffee-cream identity for covers, videos, and title cards, but confirm extracted colors from the original asset before claiming exact hex values. The orange/black personal palette is separate and not the podcast brand.
- Never upload private audio/transcripts or episode production assets to this **public skills repository**. It stores reusable instructions only.
- Do not publish to Spotify for Creators or YouTube, release a public artifact, or overwrite media without explicit approval.

## Workflow

1. **Voice brain dump:** Let the creator talk freely through ChatGPT Voice (or provide text/audio/transcript). Do not interrupt to demand a structured brief. Capture the central idea, stories, claims, audience, and useful tangents. If audio isn't accessible, use the available transcript and identify any uncertain passages.
2. **Episode brief:** Identify the one-sentence promise, listener, core takeaway, and optional target duration. Propose gaps only after the dump. The creator can accept or correct.
3. **Numbering:** Run `python3 <skill dir>/scripts/next_episode.py --root "<current production folder>"`. Always inspect the current local folders and optional episodes.json. Never rely on chat history, a fixed path, or example IDs. Ask once in Egyptian Arabic, using the actual preview IDs: "أعمل فولدر الحلقة في نفس السيزون بـ … ولا نبدأ سيزون جديد بـ …؟" Wait for the choice. Skip the question if creation and season were already specified. For an empty root confirm the first ID. If unavailable or unrecognized, request the folder listing before proceeding. If the script stops with an error, show the creator what it says and fix the cause together; never work out an ID by hand. Never switch seasons automatically.
4. **Folder:** Upon confirmation create the episode under the separate local production root, for example `Season-01/S01E06-slug/`. Use `--create ID --slug topic` with the chosen preview ID to avoid collisions. The script prints the new folder's path, and uses the season's existing folder when there is one. Create `brief.md`, `storyline.md`, `research.md`, `cue-cards.md`, `publishing.md`, and folders `source/`, `audio/`, `artwork/`, `video/`, `exports/`. Never overwrite an existing episode.
5. **Research and fact checking:** Verify reports, dates, research findings, product names, numerical claims, and source links. Clearly distinguish personal experience from published evidence and flag unverified details. Keep research in `research.md`.
6. **Storyline:** Organize an opening hook, the problem, personal observations, the explanation, practical examples, lessons, and a focused ending. Avoid redundancy and misplaced digressions. Give transitions from idea to idea.
7. **Cue cards:** Build short, detailed Egyptian-Arabic speaking prompts: one card per section, bullets for real stories and examples, a single transition line, and no scripted paragraphs unless asked. Generate an offline RTL HTML deck with large type, 16:9 layout, next on **right-arrow** and previous on **left-arrow**, coherent numbering/progress, fullscreen and overview shortcuts. Preserve English technical terminology.
8. **Record and edit:** The creator records locally (GarageBand or DaVinci Resolve). Offer a practical mic/levels checklist; preserve the original raw take. Review the transcript and audio when actually available; suggest edit in/out timecodes based on real evidence. Never claim to have listened when only reading text.
9. **Podcast and video assets:** Prepare an episode cover using the approved Tech Spresso visual identity, short promotional graphics, a motion-graphics plan and a YouTube 16:9 video with kinetic typography/captions and timecoded visuals where possible. Render previews for approval before scaling. Keep soundtrack/voice unchanged unless editing is requested.
10. **Publishing:** Prepare final audio for Spotify for Creators, final video for YouTube, title/description, source links, chapters, and social excerpts. Run the checklist and request final approval. Do not publish autonomously.

## Production layout

```
TechSpresso/
  brand/                       # podcast logo, approved colors, reusable assets
  episodes.json                # local registry; not in this skills repository
  Season-01/
    S01E05-ai-literacy/
      brief.md
      research.md
      storyline.md
      cue-cards.md
      publishing.md
      source/                  # original brain dump / transcript
      audio/                   # raw takes, editing project / masters
      artwork/                 # cover and thumbnail
      video/                   # kinetic typography / motion graphic files
      exports/                 # deliverables for Spotify and YouTube
```

The script reads episode IDs only from folders directly in the root and in the `Season-*` folders. The ID comes first in the folder name. Reserve any other number in `episodes.json`, which is a list, or an object with an `episodes` list. Each entry is an ID, or an object with an `id` and any other fields:

```json
["S01E06", {"id": "S01E07", "title": "Agents"}]
```

The script stops if it cannot read an entry, so that it never offers a reserved number again.

For very large episodes, use `S01E99` followed by `S01E100` without truncation. Do not mix preview/test numbers with real reserved episode numbers.

## Quality gates

- **Brief:** Is there one clear listener promise?
- **Storyline:** Do the stories support that promise and progress naturally?
- **Research:** Are externally verifiable claims sourced and honest?
- **Cards:** Can the creator improvise from them in Egyptian Arabic without reading a script?
- **Brand:** Does the cover/video match the approved logo palette?
- **Audio:** Is the voice intelligible, clean, and free of accidental clipping?
- **Delivery:** Are episode ID, audio, cover, video, descriptions, and links consistent?
- **Approval:** Has the creator approved release/publishing?

## Examples

**Input:** "عندي فكرة حلقة جديدة، هفتح فويس وأرمي كل الأفكار اللي عندي."

**Response:** Invite the natural voice dump first; summarize the premise and anecdotes afterward. Do not create or reserve an episode ID yet.

**Input:** "خلصنا ترتيب الأفكار، اعمللي Cue Cards زي S01E05."

**Response:** Produce Egyptian-Arabic talking-point cards, then an offline RTL HTML presentation with consistent right-arrow next navigation and Tech Spresso styling.

**Input:** "ابدأ الحلقة الجديدة في الفولدر."

**Response:** Inspect the real production root and registry, propose the next unused `SxxExx`, confirm, then invoke the folder scaffold safely. If not mounted, explain the limitation and supply the exact local steps.
