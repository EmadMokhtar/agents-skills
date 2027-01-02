# /// script
# requires-python = ">=3.11"
# dependencies = ["markdown-it-py>=3,<5"]
# ///
"""Create, verify, and publish Ghost drafts. Never sends a newsletter."""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import re
import sys
import time
import uuid
from datetime import UTC, datetime
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from markdown_it import MarkdownIt

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
ID = re.compile(r"[a-zA-Z0-9_-]+")
# Ghost checks the extension and the content type. Python's own list depends on its version and
# on the computer, so the types are fixed here.
IMAGE_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}
META_FIELDS = {
    "slug",
    "tags",
    "custom_excerpt",
    "meta_title",
    "meta_description",
    "feature_image",
    "feature_image_alt",
    "feature_image_caption",
}
# Ghost keeps the saved value of a field that an update leaves out, so an update sends these.
CLEARED_FIELDS = {field: None for field in META_FIELDS - {"slug", "tags"}} | {"tags": []}
LIST_BLOCKS = {"paragraph_open", "bullet_list_open", "ordered_list_open"}


class GhostError(Exception):
    """A recoverable problem requiring an explicit decision or reconciliation."""


def nonempty(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise GhostError(f"{name} must be a nonempty string.")
    return value.strip()


def validate_slug(value: str) -> str:
    if not SLUG.fullmatch(value):
        raise GhostError("Slug must use lowercase ASCII letters, numbers, and single hyphens.")
    return value


def validate_id(value: str) -> str:
    if not ID.fullmatch(value):
        raise GhostError("Invalid Ghost post ID.")
    return value


def https_url(value: str) -> bool:
    try:
        parts = urlsplit(value)
        return (
            parts.scheme == "https"
            and bool(parts.hostname)
            and not parts.username
            and not parts.password
        )
    except ValueError:
        return False


def inside(root: Path, path: Path) -> Path:
    path = path.resolve()
    if not path.is_relative_to(root.resolve()):
        raise GhostError("A post, metadata file, or image is outside the authorized project.")
    if not path.is_file():
        raise GhostError(f"Missing file: {path.name}")
    return path


def image_source(src: str, post: Path, root: Path) -> Path | str:
    if https_url(src):
        return src
    parts = urlsplit(src)
    if parts.scheme or parts.netloc or parts.query or parts.fragment:
        raise GhostError("Images must be project-relative files or HTTPS URLs.")
    relative = Path(unquote(parts.path))
    if relative.is_absolute():
        raise GhostError("Use a project-relative image path.")
    path = inside(root, post.parent / relative)
    if path.suffix.lower() not in IMAGE_TYPES:
        raise GhostError(f"Unsupported image format: {path.name}")
    return path


def check_link(href: str) -> None:
    """Refuse a link to a local file: it does not exist on the published site."""
    if not href.startswith(("/", "#")) and not urlsplit(href).scheme:
        raise GhostError(
            f"Link target '{href}' is not a web address. Use the published URL, "
            "a site path that starts with '/', or '#section'."
        )


def walk(tokens):
    for token in tokens:
        yield token
        yield from walk(token.children or [])


def check_nesting(tokens) -> None:
    """Refuse nesting that Ghost's HTML importer reorders, joins or drops.

    A list item keeps one paragraph and nested lists. A quote keeps paragraphs. Ghost turns
    every image into a block of its own, so it cannot stay inside a list, quote, heading or link.
    Ghost keeps a table as HTML, so a linked image is safe there.
    """
    parents = []  # [token type, number of blocks seen inside it]
    for token in tokens:
        if token.nesting < 0:
            parents.pop()
            continue
        # The body starts on the second line of the file.
        line = f"Line {token.map[0] + 2}: " if token.map else ""
        if parents:
            parent, blocks_before = parents[-1]
            parents[-1][1] += 1
            second_paragraph = token.type == "paragraph_open" and blocks_before > 0
            if parent == "list_item_open" and (token.type not in LIST_BLOCKS or second_paragraph):
                raise GhostError(
                    f"{line}Ghost keeps only one paragraph and nested lists in a list item. "
                    "Move other content out of the list. A numbered list can continue after it."
                )
            if parent == "blockquote_open" and token.type != "paragraph_open":
                raise GhostError(f"{line}Ghost keeps only paragraphs in a quote.")
        if token.type == "inline":
            around = {parent for parent, _ in parents}
            linked = False
            for child in token.children or []:
                if child.type in {"link_open", "link_close"}:
                    linked = child.type == "link_open"
                if child.type != "image":
                    continue
                if around & {"list_item_open", "blockquote_open", "heading_open"}:
                    raise GhostError(
                        f"{line}Ghost moves or drops an image in a list, quote or heading. "
                        "Put it in its own paragraph."
                    )
                if linked and "table_open" not in around:
                    raise GhostError(
                        f"{line}Ghost drops an image inside a link. Put the link in the text."
                    )
        if token.nesting > 0:
            parents.append([token.type, 0])


class Article:
    """Validated Markdown and approved metadata, with images resolved before any HTTP call."""

    def __init__(self, root: Path, post: Path, metadata: Path):
        self.root = root.resolve()
        self.post = inside(self.root, post)
        metadata = inside(self.root, metadata)
        source = self.post.read_text(encoding="utf-8")
        first, _, body = source.partition("\n")
        if not first.startswith("# ") or not first[2:].strip():
            raise GhostError("The first line of the Markdown article must be '# Title'.")
        self.title = first[2:].strip()
        if not body.strip():
            raise GhostError("The article body is empty.")
        self.meta = json.loads(metadata.read_text(encoding="utf-8"))
        if not isinstance(self.meta, dict) or set(self.meta) - META_FIELDS:
            raise GhostError("Metadata contains unsupported fields; see the Ghost reference.")
        self.slug = validate_slug(nonempty(self.meta.get("slug", self.post.stem), "slug"))
        self.meta = {k: v for k, v in self.meta.items() if k != "slug"}
        for key, value in self.meta.items():
            if key == "tags":
                if not isinstance(value, list) or not all(
                    isinstance(tag, str) and tag.strip() for tag in value
                ):
                    raise GhostError("tags must be an array of nonempty strings.")
                if len({tag.strip().casefold() for tag in value}) != len(value):
                    raise GhostError("Tags must not contain duplicates.")
                self.meta[key] = [tag.strip() for tag in value]
            else:
                self.meta[key] = nonempty(value, key)
        self.cover = None
        if "feature_image" in self.meta:
            self.cover = image_source(self.meta["feature_image"], self.post, self.root)
            nonempty(self.meta.get("feature_image_alt"), "feature_image_alt")
        elif "feature_image_alt" in self.meta or "feature_image_caption" in self.meta:
            raise GhostError("Feature image metadata requires feature_image.")

        self.markdown = MarkdownIt("commonmark", {"html": True}).enable(["table", "strikethrough"])
        self.tokens = self.markdown.parse(body)
        # An archived Markdown article may show the cover just after its title.
        # Ghost renders the feature image itself, so omit this one leading duplicate.
        if (
            self.cover
            and len(self.tokens) >= 3
            and self.tokens[0].type == "paragraph_open"
            and self.tokens[1].type == "inline"
            and self.tokens[2].type == "paragraph_close"
        ):
            children = self.tokens[1].children or []
            if len(children) == 1 and children[0].type == "image":
                src = children[0].attrGet("src")
                if image_source(src, self.post, self.root) == self.cover:
                    self.tokens = self.tokens[3:]

        self.images = []
        for token in walk(self.tokens):
            if token.type in {"html_block", "html_inline"}:
                raise GhostError("Convert raw HTML to supported Markdown or an image first.")
            if token.type == "heading_open" and token.tag == "h1":
                raise GhostError("Use H2 or lower for article sections; Ghost renders the title.")
            if token.type in {"text", "inline"} and ("![[" in token.content):
                raise GhostError("Convert Obsidian image links to standard Markdown first.")
            if token.type == "link_open":
                check_link(token.attrGet("href"))
            if token.type == "image":
                nonempty(token.content, "image alt text")
                self.images.append(
                    (token, image_source(token.attrGet("src"), self.post, self.root))
                )
        check_nesting(self.tokens)
        if not self.tokens:
            raise GhostError("The article body is empty after removing the leading cover.")
        self.assets = list(
            dict.fromkeys(
                asset
                for asset in [self.cover, *(asset for _, asset in self.images)]
                if isinstance(asset, Path)
            )
        )

    def payload(self, uploads: dict[Path, str], *, update: bool = False) -> dict:
        """Render with Ghost image URLs; do not change the source Markdown.

        An update also clears each metadata field that the metadata file does not have.
        """
        for token, asset in self.images:
            token.attrSet("src", uploads[asset] if isinstance(asset, Path) else asset)
        result = {
            "title": self.title,
            "slug": self.slug,
            "status": "draft",
            **(CLEARED_FIELDS if update else {}),
            **self.meta,
            "html": self.markdown.renderer.render(self.tokens, self.markdown.options, {}),
        }
        if self.cover:
            result["feature_image"] = (
                uploads[self.cover] if isinstance(self.cover, Path) else self.cover
            )
        if "tags" in result:
            result["tags"] = [{"name": tag} for tag in result["tags"]]
        return result

    def preview(self, *, update: bool = False) -> dict:
        placeholders = {
            path: f"https://dry-run.invalid/image-{i}{path.suffix}"
            for i, path in enumerate(self.assets, 1)
        }
        return {
            "dry_run": True,
            "uploads": [str(path.relative_to(self.root)) for path in self.assets],
            "post": self.payload(placeholders, update=update),
        }


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def token_for(key: str) -> str:
    try:
        kid, secret = key.split(":")
        if not re.fullmatch(r"[a-fA-F0-9]{24}", kid) or not re.fullmatch(
            r"[a-fA-F0-9]{64}", secret
        ):
            raise ValueError
        signing_key = bytes.fromhex(secret)
    except ValueError:
        raise GhostError(
            "Invalid GHOST_ADMIN_API_KEY; use the integration's Admin API key."
        ) from None
    now = int(time.time())
    header = b64(json.dumps({"alg": "HS256", "typ": "JWT", "kid": kid}).encode())
    payload = b64(json.dumps({"iat": now, "exp": now + 300, "aud": "/admin/"}).encode())
    message = f"{header}.{payload}"
    signature = b64(hmac.new(signing_key, message.encode(), hashlib.sha256).digest())
    return f"{message}.{signature}"


def refusal(exc: HTTPError) -> str:
    """Return the reason that Ghost gives for refusing a request, or an empty string."""
    if 300 <= exc.code < 400:
        return (
            f" The site redirects to {exc.headers.get('Location')}. "
            "Set GHOST_ADMIN_URL to the final admin address."
        )
    try:
        errors = json.loads(exc.read())["errors"]
        parts = [error.get(key) for error in errors for key in ("message", "context")]
    except (AttributeError, HTTPException, KeyError, OSError, TypeError, ValueError):
        return ""
    return "".join(f" {part.rstrip('.')}." for part in parts if isinstance(part, str))


class NoRedirect(HTTPRedirectHandler):
    """Never send an Admin API authorization header to a redirect target."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Ghost:
    def __init__(self, url: str, key: str, version: str, *, opener=None):
        if not https_url(url) or urlsplit(url).query or urlsplit(url).fragment:
            raise GhostError("GHOST_ADMIN_URL must be an HTTPS site or Admin API base URL.")
        if not re.fullmatch(r"v[0-9]+\.[0-9]+", version):
            raise GhostError("GHOST_API_VERSION must be a version such as v6.0.")
        base = url.rstrip("/")
        for suffix in ("/ghost/api/admin", "/ghost"):
            if base.endswith(suffix):
                base = base.removesuffix(suffix)
                break
        self.site = base
        self.base = base + "/ghost/api/admin/"
        self.key = key
        token_for(key)  # Validate before any request.
        self.version = version
        self.opener = opener or build_opener(NoRedirect())

    @classmethod
    def from_env(cls):
        return cls(
            nonempty(os.environ.get("GHOST_ADMIN_URL"), "GHOST_ADMIN_URL"),
            nonempty(os.environ.get("GHOST_ADMIN_API_KEY"), "GHOST_ADMIN_API_KEY"),
            os.environ.get("GHOST_API_VERSION", "v6.0"),
        )

    def request(self, method, path, *, data=None, content_type=None, missing_ok=False):
        url = self.base + path
        headers = {
            "Authorization": "Ghost " + token_for(self.key),
            "Accept-Version": self.version,
            "Accept": "application/json",
        }
        if content_type:
            headers["Content-Type"] = content_type
        request = Request(url, data=data, headers=headers, method=method)  # noqa: S310
        try:
            # Only validated HTTPS API URLs and fixed endpoints are used; no redirects.
            with self.opener.open(request, timeout=45) as response:
                decoded = json.loads(response.read())
        except HTTPError as exc:
            if missing_ok and exc.code == 404:
                return None
            raise GhostError(
                f"Ghost {method} failed (HTTP {exc.code}).{refusal(exc)} "
                "Read the post or slug before retrying."
            ) from None
        except (URLError, TimeoutError, OSError, ValueError):
            raise GhostError(
                f"Ghost {method} returned an unknown outcome. "
                "Read the post or slug before retrying."
            ) from None
        if not isinstance(decoded, dict):
            raise GhostError("Ghost returned an unexpected response; reconcile before retrying.")
        return decoded

    def json_request(self, method, path, post):
        return self.request(
            method,
            path,
            data=json.dumps({"posts": [post]}).encode(),
            content_type="application/json",
        )

    @staticmethod
    def single(response, resource):
        items = response.get(resource) if isinstance(response, dict) else None
        if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
            raise GhostError(f"Ghost returned an unexpected {resource} response.")
        return items[0]

    def get(self, post_id):
        return self.single(
            self.request("GET", f"posts/{validate_id(post_id)}/?formats=html,lexical&include=tags"),
            "posts",
        )

    def by_slug(self, slug):
        response = self.request(
            "GET",
            f"posts/slug/{validate_slug(slug)}/?formats=html,lexical&include=tags",
            missing_ok=True,
        )
        return None if response is None else self.single(response, "posts")

    def public_url(self) -> str:
        """Return the address of the public site, which can differ from the admin address."""
        site = self.request("GET", "site/").get("site")
        url = nonempty(site.get("url") if isinstance(site, dict) else None, "Ghost site URL")
        return url.rstrip("/")

    def upload(self, path: Path) -> str:
        boundary = uuid.uuid4().hex
        filename = re.sub(r"[^a-zA-Z0-9._-]", "-", path.name)
        mime = IMAGE_TYPES[path.suffix.lower()]
        begin = f"--{boundary}\r\n"
        disposition = f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        data = (
            (begin + disposition + f"Content-Type: {mime}\r\n\r\n").encode()
            + path.read_bytes()
            + f'\r\n{begin}Content-Disposition: form-data; name="purpose"\r\n\r\nimage\r\n'
            f"--{boundary}--\r\n".encode()
        )
        result = self.single(
            self.request(
                "POST",
                "images/upload/",
                data=data,
                content_type=f"multipart/form-data; boundary={boundary}",
            ),
            "images",
        )
        url = nonempty(result.get("url"), "uploaded image URL")
        if not https_url(url):
            raise GhostError("Ghost did not return an HTTPS image URL.")
        return url

    def summary(self, post):
        post_id = validate_id(nonempty(post.get("id"), "post ID"))
        return {
            "id": post_id,
            "title": post.get("title"),
            "slug": post.get("slug"),
            "status": post.get("status"),
            "updated_at": nonempty(post.get("updated_at"), "updated_at"),
            "published_at": post.get("published_at"),
            "url": post.get("url"),
            "editor_url": f"{self.site}/ghost/#/editor/post/{post_id}",
        }


class Content(HTMLParser):
    """Compare visible content while allowing Ghost to normalize HTML markup."""

    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.images = []
        self.text = []
        self.headings = []
        self.links = []
        self.code = []
        self._heading = None
        self._pre = None
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "img":
            self.images.append((attrs.get("src"), attrs.get("alt", "")))
        if tag == "a":
            self.links.append(attrs.get("href"))
        if tag in {"h2", "h3", "h4", "h5", "h6"}:
            self._heading = (tag, [])
        if tag == "pre":
            self._pre = []
        if tag in {"p", "h2", "h3", "h4", "h5", "h6", "li", "td", "th", "br", "pre", "blockquote"}:
            self.text.append(" ")

    def handle_endtag(self, tag):
        if self._heading and self._heading[0] == tag:
            self.headings.append((tag, " ".join("".join(self._heading[1]).split())))
            self._heading = None
        if tag == "pre" and self._pre is not None:
            self.code.append("".join(self._pre).rstrip())
            self._pre = None

    def handle_data(self, data):
        self.text.append(data)
        if self._heading:
            self._heading[1].append(data)
        if self._pre is not None:
            self._pre.append(data)

    @property
    def normalized(self):
        return " ".join("".join(self.text).split())


def full_link(href, site):
    """Write a link the way Ghost returns it: a full URL for each link to the same site."""
    if not href or href.startswith("//"):
        return href
    home = urlsplit(site)
    if href.startswith("/"):
        folder = home.path
        inside_folder = folder and (href == folder or href.startswith(folder + "/"))
        href = site + (href.removeprefix(folder) if inside_folder else href)
    parts = urlsplit(href)
    if parts.netloc != home.netloc:
        return href
    return urlunsplit(parts._replace(scheme=home.scheme, path=parts.path or "/"))


def verify_draft(actual, expected, site):
    fields = (
        "title",
        "slug",
        "status",
        "feature_image",
        "feature_image_alt",
        "feature_image_caption",
        "custom_excerpt",
        "meta_title",
        "meta_description",
    )
    mismatches = [
        field for field in fields if field in expected and actual.get(field) != expected[field]
    ]
    if "tags" in expected:
        if [x.get("name") for x in (actual.get("tags") or [])] != [
            x.get("name") for x in expected["tags"]
        ]:
            mismatches.append("tags")
    wanted = Content(expected["html"])
    if not isinstance(actual.get("html"), str):
        mismatches.append("rendered HTML")
    else:
        got = Content(actual["html"])
        if wanted.normalized != got.normalized:
            mismatches.append("body text")
        if wanted.images != got.images:
            mismatches.append("inline images or alt text")
        if wanted.headings != got.headings:
            mismatches.append("headings")
        if [full_link(x, site) for x in wanted.links] != [full_link(x, site) for x in got.links]:
            mismatches.append("links")
        if wanted.code != got.code:
            mismatches.append("code blocks")
    if mismatches:
        raise GhostError(
            "Draft saved but verification found differences in "
            + ", ".join(mismatches)
            + ". Open Ghost and review before publishing; do not create another draft."
        )


def require_revision(post, expected):
    if post.get("status") != "draft":
        raise GhostError("Refusing to modify a non-draft post.")
    if post.get("updated_at") != expected:
        raise GhostError("Ghost draft revision changed. Reread and review before updating.")


def is_update(post_id, revision):
    """Tell an update from a new draft. Refuse empty values, so an update never creates a post."""
    if post_id is None and revision is None:
        return False
    if not post_id or not revision:
        raise GhostError("Updating a draft requires both a post ID and its expected revision.")
    validate_id(post_id)
    return True


def save_draft(client, article, post_id=None, revision=None):
    update = is_update(post_id, revision)
    site = client.public_url()
    if update:
        current = client.get(post_id)
        require_revision(current, revision)
        # Never edit a different draft that happens to occupy the desired slug.
        collision = client.by_slug(article.slug)
        if collision and collision.get("id") != post_id:
            raise GhostError("Desired slug belongs to another Ghost post.")
    elif client.by_slug(article.slug) is not None:
        raise GhostError("Slug already exists; inspect it and explicitly select its ID to update.")

    uploads = {path: client.upload(path) for path in article.assets}
    payload = article.payload(uploads, update=update)
    if update:
        payload["updated_at"] = revision
        response = client.json_request(
            "PUT", f"posts/{validate_id(post_id)}/?source=html&save_revision=true", payload
        )
    else:
        # Check again after uploads in case another session created the slug.
        if client.by_slug(article.slug) is not None:
            raise GhostError("Slug appeared during uploads. Inspect it before updating.")
        response = client.json_request("POST", "posts/?source=html", payload)
    saved = client.single(response, "posts")
    saved_id = validate_id(nonempty(saved.get("id"), "saved ID"))
    if update and saved_id != post_id:
        raise GhostError(
            "Ghost returned a different ID. Inspect the remote draft before continuing."
        )
    actual = client.get(saved_id)
    if actual.get("id") != saved_id:
        raise GhostError("Ghost returned the wrong draft. Inspect it before continuing.")
    try:
        verify_draft(actual, payload, site)
    except GhostError as exc:
        raise GhostError(f"Post {saved_id}: {exc}") from None
    return client.summary(actual)


def schedule_time(value):
    try:
        when = datetime.fromisoformat(value)
        if when.utcoffset() is None or when <= datetime.now(UTC):
            raise ValueError
        return when.astimezone(UTC).isoformat().replace("+00:00", "Z")
    except (ValueError, TypeError):
        raise GhostError(
            "Schedule requires a future ISO 8601 time with an explicit offset."
        ) from None


def publish(client, post_id, revision, when=None):
    current = client.get(post_id)
    require_revision(current, revision)
    payload = {"updated_at": revision, "status": "scheduled" if when else "published"}
    if when:
        payload["published_at"] = when
    # No newsletter or email_segment query parameters: web publication only.
    client.json_request("PUT", f"posts/{validate_id(post_id)}/", payload)
    actual = client.get(post_id)
    if actual.get("id") != post_id or actual.get("status") != payload["status"]:
        raise GhostError("Publication status not verified. Inspect the post before retrying.")
    if when:
        try:
            same_time = datetime.fromisoformat(actual["published_at"]) == datetime.fromisoformat(
                when
            )
        except (KeyError, ValueError, TypeError):
            same_time = False
        if not same_time:
            raise GhostError("Scheduled time not verified. Inspect the post before retrying.")
    return client.summary(actual)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    draft = commands.add_parser("draft", help="Validate and create or update a draft")
    draft.add_argument("--root", type=Path, required=True)
    draft.add_argument("--post", type=Path, required=True)
    draft.add_argument("--metadata", type=Path, required=True)
    draft.add_argument("--post-id")
    draft.add_argument("--expected-updated-at")
    draft.add_argument("--dry-run", action="store_true")
    inspect = commands.add_parser("inspect", help="Read a saved post, or recover by exact slug")
    target = inspect.add_mutually_exclusive_group(required=True)
    target.add_argument("--post-id")
    target.add_argument("--slug")
    for action in ("publish", "schedule"):
        sub = commands.add_parser(action)
        sub.add_argument("--post-id", required=True)
        sub.add_argument("--expected-updated-at", required=True)
        sub.add_argument(
            "--confirm", action="store_true", help="Author approved this exact revision"
        )
        sub.add_argument("--dry-run", action="store_true")
        if action == "schedule":
            sub.add_argument("--at", required=True, help="Future ISO 8601 datetime with UTC offset")
    return p


def run(args):
    if args.command == "draft":
        article = Article(args.root, args.post, args.metadata)
        update = is_update(args.post_id, args.expected_updated_at)
        if args.dry_run:
            return article.preview(update=update) | {
                "post_id": args.post_id,
                "expected_updated_at": args.expected_updated_at,
            }
        return save_draft(Ghost.from_env(), article, args.post_id, args.expected_updated_at)

    if args.command == "inspect":
        client = Ghost.from_env()
        if args.post_id is not None:
            post = client.get(args.post_id)
        else:
            post = client.by_slug(args.slug)
        if post is None:
            raise GhostError("No post found for the supplied slug.")
        return client.summary(post) | {
            "html": post.get("html"),
            "feature_image": post.get("feature_image"),
            "feature_image_alt": post.get("feature_image_alt"),
            "tags": post.get("tags"),
            "custom_excerpt": post.get("custom_excerpt"),
            "meta_title": post.get("meta_title"),
            "meta_description": post.get("meta_description"),
        }

    validate_id(args.post_id)
    when = schedule_time(args.at) if args.command == "schedule" else None
    if args.dry_run:
        return {
            "dry_run": True,
            "action": args.command,
            "id": args.post_id,
            "expected_updated_at": args.expected_updated_at,
            "published_at": when,
        }
    if not args.confirm:
        raise GhostError("Explicit approval is required; use --confirm only after author approval.")
    return publish(Ghost.from_env(), args.post_id, args.expected_updated_at, when)


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        print(json.dumps(run(args), indent=2, ensure_ascii=False))
    except (GhostError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
