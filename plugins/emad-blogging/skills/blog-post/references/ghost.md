# Ghost publishing

Use the bundled [Ghost client](../scripts/ghost.py) from the skill directory. It uses the Ghost Admin API, not the read-only Content API, and never sends newsletter mail. It requires Python 3.11+ and `markdown-it-py` (declared in its inline script metadata). Run it with `uv run --script`, or with Python where that dependency is already installed. Do not install unapproved dependencies or handle keys in chat.

## Setup

The author creates a dedicated custom integration in Ghost Admin under Settings → Integrations. Its Admin API key and API URL are available there. Ask the author to inject the key into the process securely using their secret manager or environment; never print, persist, request in chat, or commit it.

- `GHOST_ADMIN_URL`: the approved HTTPS admin site URL, or full `/ghost/api/admin/` URL.
- `GHOST_ADMIN_API_KEY`: the secret integration key, injected only into the publishing command.
- `GHOST_API_VERSION`: compatible major API version, e.g. `v6.0` (default); confirm the site's version.

The configured URL and version are safe to keep in `.blogging/config.toml`; export them to these environment variables at runtime. Confirm the destination with the author before using credentials against it. The client uses short-lived signed tokens and refuses HTTP and redirects. Do not use a real key or site when testing the skill.

## Prepare files

From the agreed project root, use the final Markdown article with a first-line `# Title`, H2+ sections, supported Markdown (including tables, fenced code and relative images), no frontmatter, raw HTML or Obsidian-only links. The client renders the title as the Ghost title, not a second body heading. When the first body paragraph is a standalone copy of the feature image, the client removes that duplicate from the Ghost body without changing the file.

Ghost's importer moves, joins or drops some nested content, so the client refuses it before any upload and names the line:

- A list item can hold one paragraph and nested lists. Move code blocks, images, tables, quotes and second paragraphs out of the list. Do not indent them. A numbered list continues after them when the next item has the next number (`2.`).
- A quote can hold only paragraphs.
- An image needs its own place in the text, not inside a list, quote, heading or link. Inside a table, an image can have a link.

Links must work on the published site: use a full URL, a site path such as `/older-post/`, or `#section`. The client refuses links to local files such as `older-post.md`. Ask the author for the published URL of that post.

Get the author's agreement before you change the layout of an approved article for these limits.

Place separate approved metadata in `.blogging/drafts/<slug>/metadata.json`, for example:

```json
{
  "slug": "review-friction",
  "tags": ["Engineering", "AI"],
  "custom_excerpt": "What I learned about review friction.",
  "meta_title": "Review friction",
  "meta_description": "A practical look at code review after adopting agents.",
  "feature_image": "output/imagegen/review-friction-feature.png",
  "feature_image_alt": "An engineer comparing two code review workflows"
}
```

The slug defaults to the filename stem; it must use lowercase ASCII kebab-case. All fields are optional except alt text when providing a feature image (optional `feature_image_caption` is also supported). Image paths are relative to the Markdown file, not the JSON file. Use existing HTTPS image URLs or files inside the authorized project, with meaningful alt text. Local PNG, JPEG, WebP and GIF are supported. Ghost does not accept AVIF uploads, so convert those files first. Export native Page attachments to confirmed local files first. The client rejects unknown metadata fields, paths outside the project, missing assets, and raw HTML; it does not modify the Markdown or upload local files referenced only in code blocks.

The returned HTML will be imported by Ghost into its native Lexical editor. This conversion can be lossy for some formats. Verify the resulting text, headings, code blocks, links, images, tags and metadata; inspect the actual editor or preview for layout, including code, tables and figures, before approval. Do not equate API verification with a visual preview.

## Dry-run, draft, inspect

In the project directory, locate the installed skill's script and set `GHOST_CLI` to its actual path. Use the following command, substituting the actual post and metadata paths:

```sh
uv run --script "$GHOST_CLI" draft --root . \
  --post review-friction.md \
  --metadata .blogging/drafts/review-friction/metadata.json --dry-run
```

Dry-run is offline and does not need a key or send any requests. It lists local uploads and shows the rendered draft payload with placeholder image URLs. After review and authorization to create a draft, run the same command without `--dry-run`. The client checks the slug before creation, uploads each distinct local asset once per operation, uses returned HTTPS URLs, and reads the saved post by ID to verify its contents and status. A successful result contains the post ID, slug, status, updated_at revision, site URL and editor URL.

If the call times out, an upload succeeds before a failure, the slug already exists, or verification fails, stop. Do not re-create blindly. Inspect the saved post or collision by exact slug or ID:

```sh
uv run --script "$GHOST_CLI" inspect --slug review-friction
uv run --script "$GHOST_CLI" inspect --post-id "$POST_ID"
```

Repeated attempts may upload additional images; the client does not delete remote assets or posts automatically. If the post exists, get the author's agreement to attach its ID to the current article. Never modify unrelated or non-draft content.

To edit a known draft, use the same draft command plus `--post-id "$POST_ID" --expected-updated-at "$REVISION"`, where the revision is the exact timestamp returned by a fresh inspection and agreed with the author. Write the real values into the command: shell variables can be lost between commands, and the client refuses empty values. Ghost rejects stale revisions. The metadata file replaces the draft's metadata, including tags: an update clears each supported field that the file does not have, also when the author set it by hand in Ghost. Inspect the draft first, and copy the values to keep into the metadata file. The dry-run of an update shows the cleared fields as `null`, and no tags as `[]`. If the desired slug differs, check for conflicts and approve that change. Record the returned ID and new revision in draft state after successful creation or update. Verify the actual preview with the author, and renew approval if content changes.

## Publish or schedule

Do not call either mutation until the author explicitly approves the requested action and the exact current verified draft. Read the draft again; if its revision or status changed, stop and review. Share the destination/title, approved metadata, editor link, and exact schedule (if applicable) with the author.

```sh
uv run --script "$GHOST_CLI" publish \
  --post-id "$POST_ID" --expected-updated-at "$REVISION" --confirm

uv run --script "$GHOST_CLI" schedule \
  --post-id "$POST_ID" --expected-updated-at "$REVISION" \
  --at "2030-06-12T09:00:00+02:00" --confirm
```

Use one action, not both. Scheduling requires the actual future date, time, and offset for the author's chosen timezone (check daylight saving time if relevant); the client normalizes the time to UTC. `--confirm` indicates the author specifically approved that action and revision. `--dry-run` can be added to inspect the intended operation offline; it does not constitute approval. Publication only changes the web post status; it does not send newsletters. If the author wants an email edition, handle that separately with explicit permission using the site's approved workflow. Fetch and verify the resulting status and scheduled time. Do not claim success on unknown outcome, do not automatically reschedule, and do not retry a mutation without reconciliation.

Official references: [Admin API authentication](https://docs.ghost.org/admin-api), [creating posts](https://docs.ghost.org/admin-api/posts/creating-a-post), [updating posts](https://docs.ghost.org/admin-api/posts/updating-a-post), [uploading images](https://docs.ghost.org/admin-api/images/overview), [scheduling](https://docs.ghost.org/admin-api/posts/scheduling-a-post).
