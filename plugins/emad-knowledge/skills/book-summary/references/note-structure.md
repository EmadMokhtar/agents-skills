# Recall note structure

Use these sections in this order. Every section earns its place: if a section would be empty
or invented, leave it as a prompt for the user, not as made-up text.

## Frontmatter

```yaml
---
title: "<Book title>"
author: "<Author>"
tags:
  - book
  - book/summary
  - <topic tag, for example self-dev or psychology>
created: <today, YYYY-MM-DD>
status: reading        # reading | finished | to-read
format:                # audiobook | print | ebook. Leave blank if unknown.
published: <year>
rating:                # the user's, leave blank
description: "<one sentence: what the book argues>"
---
```

Keep the double quotes around `title`, `author` and `description`. Without them, a value that
contains `: ` is invalid YAML, and the note loses its properties. Write a double quote inside a
value as `\"`.

Follow the naming the user's existing notes already use (for example `tags` versus
`categories`) when you can see them.

## Sections

1. **TL;DR**: three sentences at most. The claim, the mechanism, the evidence.
2. **One-line takeaway**: the single idea to keep.
3. **Warning** (only when it applies): when the book rests on contested evidence, one short
   warning here, and the detail later under criticism.
4. **Core thesis**: three to five bullets.
5. **Big ideas**: five to ten. Each one has:
   - **The idea**: what the author claims.
   - **The example**: the study, story or case that makes it stick.
   - **So what**: what it changes for the reader.
6. **Chapter map**: a table with `#`, `Chapter`, `In one line`, `Apply it in real life`. If the
   chapter titles or numbers come from third-party summaries, say so in a note above the
   table.
7. **Key terms and models**: a table of `Term` and `Meaning`.
8. **Quotes worth keeping**: only quotes you are sure of, each under about 15 words.
9. **Recall check**: 8 to 10 flashcards. The question asks for recall. The answer is complete.
10. **Experiments to try**: task checkboxes (`- [ ]`). Each one is specific and can be done in
    a week.
11. **Context and criticism**: the author and their background, the year, books it sits next
    to, and the real criticisms. Include what still holds up after the criticism.
12. **My highlights**: the highlights the user gave you, marked as theirs. If they gave none,
    leave it empty, with one line telling the user to paste highlights here.
13. **My takeaways**: empty.
14. **Related**: links to related notes, only when the user agreed.
15. **Open questions**: questions the book leaves open. They help the user think, so write
    them as questions.
16. **How this note was built**: one callout. Say whether it came from research only, or from
    research and the user's own highlights. Name anything thin or unverified.

## Two renderings

### Obsidian (the destination is in a vault, or the user says Obsidian)

The `.obsidian` folder is at the top of the vault, so look for it in the destination and in
every folder above it.

- Callouts: `> [!abstract] TL;DR`, `> [!warning]`, `> [!info] How this note was built`.
- Flashcards as collapsible callouts:

  ```markdown
  > [!question]- What is the question?
  > The full answer.
  ```

- Links to other notes as `[[Note name]]`. Inline tags such as `#book` on the first line
  after the frontmatter.
- Do not use Dataview queries unless the user's vault already uses them.

### Plain Markdown (everything else)

- Use a blockquote with a bold label instead of callouts: `> **TL;DR** ...`.
- Flashcards as collapsible HTML, which most Markdown viewers show:

  ```markdown
  <details><summary>What is the question?</summary>

  The full answer.

  </details>
  ```

- Links as normal Markdown links, or plain names when there is nothing to link to.

## Quality checks before you save

- Could the user answer each flashcard from the note alone?
- Does each experiment name a concrete action, not "reflect on" something?
- Is each claim about the book traceable to a source you read or to well-known facts?
- Did you say what you could not verify?
