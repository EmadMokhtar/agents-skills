# Roadmap

## Done

- The repository: one Agent Plugin per category, generated catalogs for Claude Code and
  Codex, this site, free CI checks, opt-in evals, and per-plugin releases.
- First skill: [`conventional-commits`](skills/emad-coding/conventional-commits.md) in
  `emad-coding`.
- [`hiring-contact-finder`](skills/emad-jobs/hiring-contact-finder.md) in `emad-jobs`: finds the
  hiring manager or recruiter behind a job post and drafts a short, professional message.
- [`job-scout`](skills/emad-jobs/job-scout.md) in `emad-jobs`: runs a job search from one
  folder. An intake interview writes the criteria to `profile.yaml`; each run polls company job
  boards, verifies roles are live, scores them, keeps a deduplicated tracker with a kanban
  board, and tailors the resume without inventing anything. It tracks which hiring platforms
  and channels reach a person, and hands off to `hiring-contact-finder` to reach the people
  behind a role. It checks where it runs first: it works on the folder directly in a coding
  agent, and from uploaded files in a chat app's sandbox.
- [`repo-setup`](skills/emad-coding/repo-setup.md) in `emad-coding`: sets up or completes a
  repository the way PyFR is set up, for any language: Conventional Commits, one `just check`
  recipe for CI, a documentation site, releases with commitizen, Dependabot, security scans, and
  a checklist of one-time GitHub settings.
- [`podcast-production`](skills/emad-podcast/podcast-production.md) in `emad-podcast`: takes a
  Tech Spresso episode from an Egyptian-Arabic voice brain dump to research, storyline, cue
  cards, artwork and a publishing checklist. A script previews the next episode number from
  the production folder, and creates the episode folder after the creator chooses.
- [`book-summary`](skills/emad-knowledge/book-summary.md) in `emad-knowledge`: researches a book
  and writes a note built for recall, with flashcards, experiments to try, and the real criticism
  of the book. It can also write a long-form chapter-by-chapter summary.
- [`youtube-summary`](skills/emad-knowledge/youtube-summary.md) in `emad-knowledge`: turns a video
  into a note with timestamps and flashcards. It says whether the note came from a transcript,
  the chapters, or write-ups by other people.

- [`blog-post`](skills/emad-blogging/blog-post.md) in `emad-blogging`: develops a blog article
  from a brain dump through research, collaborative writing, visuals and an approved Ghost draft.
  It resumes from checkpoints and uses a bundled Admin API client for verified publication.

## Next

- Language packs for `repo-setup`: the lint and test jobs for Python, Go and Node, added to
  the `check` recipe on request.
- Move Emad's existing skills into this repository, starting with `writing-skill-evals` from
  [skill-evaluator](https://github.com/EmadMokhtar/skill-evaluator).

## Later, only when needed

- A Cursor catalog (`.cursor-plugin/marketplace.json`), if someone needs the Cursor
  Marketplace.
- MCP servers (`mcp.json`), when a skill needs one.
- Moving the site from MkDocs Material to its successor, Zensical, together with Emad's
  other projects.
