# book-summary

Turns a book you are reading or listening to into a note you can still use a month later.
Give it a title. It researches the book, asks where to store the summary, and writes a note
built for **recall**, not a book report.

## When it triggers

- You name a book and ask for a summary, key points, or notes: "summarize Atomic Habits".
- You ask it to add a book to your notes, or to help you remember what you read.
- You give only a title, or misspell it. It works out the likely book and tells you which one
  it chose.

## What it asks

**Where should the summary be stored?** It asks before it writes anything, unless you already
said. You can pick:

- a folder on your computer, such as an Obsidian vault or any notes folder;
- a notes app or connector your session really has, such as Notion or Google Drive;
- just the chat, with no file.

If you pick a folder, it looks inside first. It follows the layout and naming you already use,
offers to add the book to an index note if you have one, and never overwrites an existing note.
If you already have a note for the book, it asks whether to update it or to add a long-form
summary next to it.

## What you get

| Section | What it is for |
| --- | --- |
| TL;DR and one-line takeaway | The idea in ten seconds |
| Core thesis | What the book argues |
| Big ideas | Each as the idea, the example that makes it stick, and the "so what" |
| Chapter map | One line per chapter, and how to use it in real life |
| Key terms, quotes | The vocabulary, and a few quotes it is sure of |
| Recall check | 8 to 10 flashcards to test yourself |
| Experiments to try | Specific actions you can do in a week, as checkboxes |
| Context and criticism | The author, the background, and the real objections |
| My highlights | The highlights you gave it, or empty for you to fill in |
| My takeaways | Left empty for you |

You can also ask for a **long-form chapter-by-chapter summary**. It is written as a second
note that complements the recall note.

## Honest by design

- It searches for criticism on purpose, and puts a warning at the top when the book rests on
  contested evidence.
- It does not invent quotes, page numbers, studies or statistics.
- A closing callout says whether the note came from research only, or also from your own
  highlights. You can paste highlights later and ask it to merge them into the note.

## Requirements

Works best with web search and page fetching. It needs file access only when you choose a
folder. No scripts or packages are needed. It works in any agent that supports the
[Agent Skills format](https://agentskills.io/specification).
