# Workspace, onboarding and resume

## Choose the workspace

Use the author's selected project directory or authorized workspace. Respect its existing layout, naming, editorial and publishing instructions. Do not move old posts or add metadata to their content without permission.

If a native live document is supported, create one for the draft and keep its stable identifier/link in the draft state. Let the user edit it directly. Use the host's actual document and comment tools, not simulated controls in chat. Reread it before each update and use targeted edits. If native document features or file export are unavailable, explain the capability gap and use the user's editable Markdown file; if no persistent directory exists, ask where to save checkpoints or provide a downloadable/exportable copy.

## First-use onboarding

Ask only for missing preferences. Discover existing instructions, style guide and samples first. Confirm:

- Blog name and URL, language, intended audience, post types, preferred length.
- The author's editorial voice, sample articles they want to emulate, existing style guide, content or confidentiality boundaries.
- Cover/supporting image conventions, output directory and dimensions or aspect ratios.
- Post and image locations and publishing provider. If Ghost, its Admin API base URL and installed major API version, not the secret.

Use already provided blog articles or read accessible published samples from the blog. Note observable style patterns, quote only small examples when needed, and ask the author to approve the style guide. Do not copy an individual sample into a new article.

Create `.blogging/` only in the agreed project. Keep it separate from finished posts. A suggested nonsecret `config.toml`:

```toml
[blog]
name = "My blog"
url = "https://example.com"
language = "en"
audience = "Software engineers"
preferred_words = 1200
posts_dir = "."
images_dir = "output/imagegen"
style_guide = ".blogging/style-guide.md"

[images]
cover_aspect = "16:9"
style = "Editorial illustrations"

[publishing]
provider = "ghost"
admin_url = "https://example.com"
api_version = "v6.0"
```

Honor existing layout and style files instead of duplicating them. Do not place credentials, bearer tokens, API keys or private research in configuration. Keep unpublished drafts and state private; do not commit them to a public repository by default.

## Checkpoint and resume

Use one `.blogging/drafts/<slug>/` directory for each post, once a provisional unique slug has been chosen:

- `draft.md`: latest Markdown checkpoint of the native document or working source in a terminal workflow.
- `state.json`: stable draft identifier, native document identifier/link if applicable, source paths, phase, approved storyline and final draft version/hash, image approval, and (if created) Ghost ID, slug, status, updated_at and verified editor URL.
- `research.md` if needed: notes and sources, separate from the publishable draft.
- `metadata.json`: approved Ghost fields, using the schema in [Ghost publishing](ghost.md).

Record state and checkpoints after agreed milestones, not after each keystroke. A provisional slug can change before publication; keep the state associated with the same document, and rename/move only with agreement. After creation of a Ghost draft, retain its explicit ID and latest revision; changing its slug requires a deliberate edit, not a new post.

When resuming: find the requested post (ask if there is more than one candidate), inspect the latest document and checkpoint, summarize the current stage and next step, resolve differences between copies with the author, and reread Ghost status/revision before remote operations. An old publishing approval is not valid for a newer draft revision.

When two copies differ (for example the live document and `draft.md`):

1. Compare them, and change neither.
2. Show each difference with the text from both copies. Say which ones only add text and which ones change the same sentence.
3. Propose the combined text, and ask the author to approve or correct it.
4. Write the combined text only after they answer. A backup of the old file does not replace this approval, and neither does a general request to keep both sets of changes.
