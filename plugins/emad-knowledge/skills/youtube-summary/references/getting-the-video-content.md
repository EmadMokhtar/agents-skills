# Getting the content of a YouTube video

YouTube is hard to read from an automated environment. Many routes fail, and the failures
look alike. This page lists what tends to work, what tends to fail, and what you must not do.

## The ladder

Work from the top. Stop when you have enough real substance.

### 1. A transcript from the user

Best case. Pasted or attached text with timestamps lets you write exact anchors. Without
timestamps, write the note without anchors.

### 2. A transcript from a tool you already have

Examples: a transcript connector, or a command-line tool that is already installed. Try it
once or twice with the video id. If it returns nothing, or the request is refused, move on.

Do **not**:

- route requests around a block, or through another service that hides where they come from;
- ask the user for their login or cookies;
- install large tools just to try again.

### 3. Title, channel, chapters and description

What usually works:

- **Public metadata.** The oEmbed endpoint returns the title and the channel name for a public
  video without a login:
  `https://www.youtube.com/oembed?url=<video url>&format=json`.
- **A page fetch** often returns a bot-check page or only the title and a cut-off
  description. Treat that as partial.
- **A browser the agent can drive.** Open the video page in a real browser. On the watch
  page, the data is in two page variables:
  - `window.ytInitialPlayerResponse.videoDetails` holds the title, the channel
    (`author`), the length in seconds (`lengthSeconds`) and the description
    (`shortDescription`).
  - `window.ytInitialData` holds the chapters. Walk the object and collect the
    `chapterRenderer` nodes. Each has a title and a start time in milliseconds
    (`timeRangeStartMillis`). If there are none, the video has no chapters.
- If the description has a list of timestamps (`0:00 Intro`), those are chapters too.

Tips for browser tools:

- Some tools block output that contains a URL with a query string. Return only titles and
  timestamps, never links, and never the caption-track addresses.
- Caption-track addresses in the page data usually return an empty body when fetched. Do not
  depend on them.
- The transcript panel on the page often does not render in an automated session. If it does
  render, read it and you have rung 1 quality.

### 4. Write-ups by other people

Search for the exact video title and the speaker's name. Good sources: the speaker's own blog,
the conference page, a summary site, a newsletter, show notes, and community write-ups.

- Read at least two when you can, and compare them with the chapters.
- Say in the note that the substance comes from those write-ups, and link them.
- Do not quote the speaker from a write-up as if you had heard them.

## What to tell the user

Use one of these lines in the note's closing callout, adapted to the video:

- "Built from a transcript the user provided."
- "Built from the video's chapters and description. No transcript was available, so the key
  ideas are described in my own words and there are no quotes."
- "Built from the chapters plus published write-ups (linked below), not from a transcript."
- "Only the title and a cut-off description were available, so this note is a stub."

## When to stop and ask

If you tried rung 4 and still have only a title, a channel and a short description, stop. Tell
the user, and offer to write the note when they paste the transcript. Tell them how to copy it:
on the video page, open the description, choose **Show transcript**, then select and copy the
text.
A stub note that looks complete is worse than no note.
