# Video note structure

Use these sections in this order. If a section would be empty or invented, leave it as a
prompt for the user, not as made-up text.

## Frontmatter

```yaml
---
title: "<Video title>"
tags:
  - clipping
  - video
  - <topic tag, for example tech/ai or self-dev>
created: <today, YYYY-MM-DD>
source: https://www.youtube.com/watch?v=<id>    # clean: no si, feature or pp parameters
author: "<Speaker or creator>"
channel: "<Channel name>"
published: <YYYY-MM-DD, if known>
duration: "<H:MM:SS, if known>"
description: "<one sentence: what the video argues or shows>"
---
```

Keep the double quotes around `title`, `author`, `channel`, `duration` and `description`.
Without them, a value that contains `: ` is invalid YAML, and some tools read a duration such as
`1:02:33` as a number. Write a double quote inside a value as `\"`.

Follow the naming the user's existing notes already use when you can see them.

## Sections

1. **TL;DR**: three sentences at most. The claim, the mechanism, the evidence.
2. **The core thesis**: two to four bullets.
3. **Key ideas**: one heading per idea. Under each heading, the start time (`M:SS`) when you
   have one, and two to five bullets. Keep each idea atomic, so it can be linked on its own.
4. **Timestamped outline**: a table of `Time` and `Section`, from the chapters or the
   transcript. Include every chapter.
5. **Recall check**: 5 to 8 flashcards. The question asks for recall. The answer is complete.
6. **Why this matters to me**: prompts for the user, or goals they told you. Not your guesses.
7. **Related**: links to related notes, only when the user agreed.
8. **Open questions**: what the video leaves open, or what to check. Write them as questions.
9. **Source**: the title as a link to the clean URL.
10. **How this note was built**: one callout, using one of the lines in
    [getting-the-video-content.md](getting-the-video-content.md).

## Two renderings

### Obsidian (the destination is in a vault, or the user says Obsidian)

The `.obsidian` folder is at the top of the vault, so look for it in the destination and in
every folder above it.

- Callouts: `> [!abstract] TL;DR` and `> [!info] How this note was built`.
- Flashcards as collapsible callouts:

  ```markdown
  > [!question]- What is the question?
  > The full answer.
  ```

- Links to other notes as `[[Note name]]`. Inline tags such as `#video` on the first line
  after the frontmatter.

### Plain Markdown (everything else)

- Use a blockquote with a bold label instead of callouts: `> **TL;DR** ...`.
- Flashcards as collapsible HTML:

  ```markdown
  <details><summary>What is the question?</summary>

  The full answer.

  </details>
  ```

- Links as normal Markdown links.

## Timestamps

- Write `M:SS` for videos under an hour and `H:MM:SS` above. In Obsidian and most viewers,
  wrap them in backticks so they stay readable.
- If you know the video id, you can make each timestamp a link:
  `https://www.youtube.com/watch?v=<id>&t=<seconds>s`.
- No transcript and no chapters means no timestamps. Do not estimate.

## Quality checks before you save

- Does every timestamp come from a transcript or a chapter list?
- Is there any quotation mark around words the speaker may not have said?
- Does the closing callout say how the note was built?
- Could the user answer each flashcard from the note alone?
