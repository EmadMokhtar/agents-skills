# Blog post user guide

`blog-post` is part of [emad-blogging](../skills/emad-blogging/blog-post.md).
It helps you turn an idea into an article in your own voice, with an agent as
your editor and research partner. You can stop, edit, or resume at any stage.

## Workflow

```mermaid
flowchart TD
    A[Brain dump or interview] --> B[Research and alternative perspectives]
    B --> C[Storyline and five title suggestions]
    C --> D{Author approves}
    D -->|Revise| C
    D -->|Yes| E[Collaborative writing]
    E --> F[Editorial and technical review]
    F --> G{Author approves}
    G -->|Revise| E
    G -->|Yes| H[Propose cover and supporting images]
    H --> I{Approve image concepts}
    I -->|Revise| H
    I -->|Yes| J[Generate, verify and save images]
    J --> K[Save final Markdown and metadata]
    K --> L[Dry-run and create Ghost draft]
    L --> M[Verify draft and preview]
    M --> N{Publishing decision}
    N -->|No publication| O[Keep as draft]
    N -->|Explicit approval| P[Schedule]
    N -->|Explicit approval| Q[Publish now]
```

Start a conversation in your blog project or select the folder holding your
articles. You can bring an existing document, or describe an idea directly:

> I want to write about how code reviews changed after my team adopted agents.
> Let me brain-dump first, then interview me about what actually happened.

The agent should listen, ask for real examples and the intended reader, and
suggest a few relevant readings and opposing viewpoints. It should not invent
your experience. It proposes five titles and a storyline for your approval.
Research can be skipped if the post is mostly personal, but factual claims
still need a check.

## Writing together

When your agent has a native collaborative document (such as ChatGPT Pages),
it uses that document for the draft. You can edit it yourself, select a section
and leave feedback. The agent addresses the feedback in context instead of
rewriting the whole article. Availability depends on the host, not the skill
format. In an agent without a live editor, the same workflow uses an editable
Markdown file.

The agent keeps checkpoints, and learns from your existing style guide and
sample posts with your approval. It proposes the visual concepts after you
approve the article, creates assets if image generation is available, and
verifies those files. If a capability is missing, it tells you and still
produces Markdown and a handoff.

## Set up your blog

On first use, tell the agent your blog URL, preferred audience and article
length, writing style, image conventions and publishing platform. It can read
existing project guidance and public sample articles before asking you again.

The default project layout is:

```text
.blogging/
  config.toml
  style-guide.md
  drafts/
    <slug>/
      draft.md
      state.json
      research.md
      metadata.json
<slug>.md
output/imagegen/
  <slug>-feature.png
```

Your existing blog layout takes precedence. The working state records the
current document, phase, decisions and Ghost draft ID/revision; it never
contains credentials. The final article and assets are saved locally. Resume
later by asking:

> Continue my post about code reviews from the last checkpoint.

If the live document and the checkpoint both changed since the last session, the
agent shows you the differences and the combined text it proposes. It changes
neither copy until you approve that text.

## Connect Ghost (optional)

1. In Ghost Admin, open Settings → Integrations and create a custom
   integration for the blog skill.
2. Make the integration's Admin API key available securely in the publishing
   environment as `GHOST_ADMIN_API_KEY`. Never paste it into chat, source
   files, or a public repository.
3. Set `GHOST_ADMIN_URL` to the approved HTTPS site or Admin API URL and
   `GHOST_API_VERSION` to the version supported by your blog (default
   `v6.0`).
4. Ensure Python 3.11+ and [uv](https://docs.astral.sh/uv/) are available;
   the bundled client declares its Markdown rendering dependency. If your
   Python environment already has `markdown-it-py`, it can run the script
   directly.

The agent proposes tags, slug, excerpt, SEO metadata, and feature image/alt
text. It runs an offline dry-run before uploading anything, then creates a
Ghost draft after authorization. It reads the saved content back. Open the
returned editor URL and review the draft. Ghost's HTML-to-editor conversion
can be lossy, so the visual preview matters even if the API checks pass.

Ghost cannot keep a code block, image or second paragraph inside a list item,
or a list inside a quote. The client refuses such an article before it uploads
anything, and names the line. Put the code block between the numbered steps
instead of inside them. Links to local files, such as `older-post.md`, are
refused too: use the published URL or a site path such as `/older-post/`.

You can leave the article as a draft, or explicitly approve publishing now
or scheduling at a specific date, time and timezone. Updates require the
known post ID and current revision, so an accidental retry cannot simply
overwrite a different or more recent draft. No newsletter is sent.

An update makes the draft's metadata match `metadata.json`. It clears an
excerpt, cover, tag list or SEO field that the file does not have, even if you
set it by hand in Ghost. The dry-run shows these fields as `null`.

To use the client directly, see the
[command reference](https://github.com/EmadMokhtar/agents-skills/blob/main/plugins/emad-blogging/skills/blog-post/references/ghost.md).
Without credentials or network access, the writing process still works;
the Markdown, images and approved metadata remain ready for a later session.

## Example prompts

- "Interview me about the idea before we write anything."
- "Read my draft and suggest five titles and a better narrative."
- "Challenge this argument and recommend a few things to read."
- "Revise only the paragraph I selected. Keep the rest."
- "Propose a cover and a diagram of the architecture."
- "Create a Ghost draft with these approved images. Do not publish."
- "Show me the verified draft and then ask when I want to publish."
