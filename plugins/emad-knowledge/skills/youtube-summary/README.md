# youtube-summary

Turns a YouTube video into a note you can review in five minutes. Share a link. It asks where
to store the note, gets what it can from the video, and tells you plainly how the note was
built.

## When it triggers

- You share a YouTube link (`youtube.com` or `youtu.be`) and ask for a summary, the main
  points, or notes.
- You ask it to turn a talk or a tutorial into a note you can review later.
- You paste only the link.

## What it asks

**Where should the note be stored?** It asks before it writes anything, unless you already
said. You can pick:

- a folder on your computer, such as an Obsidian vault or any notes folder;
- a notes app or connector your session really has, such as Notion or Google Drive;
- just the chat, with no file.

If you pick a folder, it looks inside first and follows the layout and naming you already use.
It never overwrites an existing note.

## How it reads the video

YouTube is hard to read from an automated session, so the skill works down a ladder and says
which rung it used:

1. a transcript you paste or attach;
2. a transcript from a tool the agent already has;
3. the video's title, channel, chapters and description;
4. write-ups by other people, such as blog posts and show notes.

It never invents a quote or a timestamp. Timestamps come only from a transcript or the
chapter list. If it can reach only the title and a cut-off description, it stops and asks for
the transcript instead of writing a note that looks complete and is not.

To copy a transcript: open the video, open the description, choose **Show transcript**, then
select and copy the text.

## What you get

| Section | What it is for |
| --- | --- |
| TL;DR and core thesis | The video in ten seconds |
| Key ideas | One short section per idea, each with its start time |
| Timestamped outline | A table of the whole video |
| Recall check | 5 to 8 flashcards to test yourself |
| Why this matters to me, Related, Open questions | For you to fill in and connect |
| How this note was built | Transcript, chapters, or write-ups, and what could not be checked |

If the video describes something you could build, it offers a separate companion note with the
steps, instead of making the recall note longer.

## Requirements

Works best with a way to read YouTube: a transcript tool, a browser the agent can drive, or web
search and page fetching. It needs file access only when you choose a folder. No scripts or
packages are needed. It works in any agent that supports the
[Agent Skills format](https://agentskills.io/specification).
