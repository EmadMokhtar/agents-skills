"""Exercise the bundled publisher without credentials or network access."""

import base64
import hashlib
import hmac
import importlib.util
import io
import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / (
    "plugins/emad-blogging/skills/blog-post/scripts/ghost.py"
)
spec = importlib.util.spec_from_file_location("blog_ghost", SCRIPT)
ghost = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ghost)

POST_ID = "1234567890abcdef12345678"
REVISION = "2026-01-02T10:00:00.000Z"
LATER = "2026-01-02T10:01:00.000Z"
KEY = "a" * 24 + ":" + "b" * 64
BASE = "https://blog.example.test"
COVER = "https://blog.example.test/content/images/cover.png"
FIGURE = "https://blog.example.test/content/images/figure.png"


class MockGhost:
    """An in-memory Admin API transport with revision and slug checks."""

    def __init__(self):
        self.calls = []
        self.post = None
        self.lossy = False
        self.site_url = f"{BASE}/"

    def open(self, request, timeout):
        parsed = urlsplit(request.full_url)
        method = request.method
        path = parsed.path.removeprefix("/ghost/api/admin/")
        self.calls.append((method, path, parsed.query, request.data))
        assert timeout == 45
        assert parsed.hostname == "blog.example.test"
        assert request.get_header("Authorization").startswith("Ghost ")
        assert request.get_header("Accept-version") == "v6.0"
        if path == "site/":
            assert method == "GET"
            return self.response({"site": {"title": "Blog", "url": self.site_url}})
        if method == "GET":
            missing = self.post is None or (
                path.startswith("posts/slug/") and path != f"posts/slug/{self.post['slug']}/"
            )
            if missing:
                raise HTTPError(request.full_url, 404, "Not found", {}, None)
            return self.response({"posts": [self.post]})
        if path == "images/upload/":
            assert request.data and b'name="file"' in request.data
            assert b'name="purpose"' in request.data
            url = COVER if b'filename="cover.png"' in request.data else FIGURE
            return self.response({"images": [{"url": url}]})
        payload = json.loads(request.data)["posts"][0]
        if method == "POST":
            assert self.post is None
            assert parsed.query == "source=html"
            self.post = payload | {"id": POST_ID, "updated_at": REVISION}
        else:
            assert method == "PUT"
            assert path == f"posts/{POST_ID}/"
            assert payload["updated_at"] == self.post["updated_at"]
            assert "newsletter" not in parsed.query and "email_segment" not in parsed.query
            self.post = self.post | payload | {"updated_at": LATER}
        if self.lossy and "html" in payload:
            self.post["html"] = self.post["html"].replace("<h2>Learnings</h2>", "<p>Learnings</p>")
        if "html" in payload:
            # Ghost stores links to its own site as full URLs, with a slash after a bare domain.
            site = self.site_url.rstrip("/")
            html = self.post["html"].replace('href="/', f'href="{site}/')
            if not urlsplit(site).path:
                html = html.replace(f'href="{site}"', f'href="{site}/"')
            self.post["html"] = html
        self.post["url"] = f"{BASE}/{self.post['slug']}/"
        return self.response({"posts": [self.post]})

    @staticmethod
    def response(payload):
        return io.BytesIO(json.dumps(payload).encode())

    @property
    def mutations(self):
        return [item for item in self.calls if item[0] != "GET"]


@pytest.fixture
def article(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets/cover.png").write_bytes(b"cover")
    (tmp_path / "assets/figure.png").write_bytes(b"figure")
    post = tmp_path / "review-friction.md"
    post.write_text(
        "# Review friction\n\n"
        "![Cover](assets/cover.png)\n\n"
        "## Learnings\n\n"
        "A **concrete** [example](https://example.com).\n\n"
        "![Flow diagram](assets/figure.png)\n\n"
        "![Repeated diagram](assets/figure.png)\n\n"
        "```python\nprint('hello')\n```\n"
        "| Input | Output |\n| --- | --- |\n| one | two |\n",
        encoding="utf-8",
    )
    meta = tmp_path / "metadata.json"
    meta.write_text(
        json.dumps(
            {
                "slug": "review-friction",
                "feature_image": "assets/cover.png",
                "feature_image_alt": "Cover",
                "tags": ["Engineering", "AI"],
                "custom_excerpt": "A post about review friction.",
                "meta_title": "Review friction",
                "meta_description": "A practical example.",
            }
        ),
        encoding="utf-8",
    )
    return ghost.Article(tmp_path, post, meta)


def test_preview_offline_and_preserves_source(article, monkeypatch):
    monkeypatch.delenv("GHOST_ADMIN_URL", raising=False)
    monkeypatch.delenv("GHOST_ADMIN_API_KEY", raising=False)
    original = article.post.read_text()
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "draft",
            "--root",
            str(article.root),
            "--post",
            str(article.post),
            "--metadata",
            str(article.root / "metadata.json"),
            "--dry-run",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["dry_run"]
    assert len(plan["uploads"]) == 2
    assert plan["post"]["status"] == "draft"
    assert plan["post"]["feature_image"].startswith("https://dry-run.invalid/")
    html = plan["post"]["html"]
    assert html.count("<img ") == 2
    assert "<h2>Learnings</h2>" in html
    assert "<strong>concrete</strong>" in html
    assert "<table>" in html and "<pre><code" in html
    assert "assets/figure.png" not in html
    assert article.post.read_text() == original


def test_create_verify_and_dedupe(article):
    server = MockGhost()
    client = ghost.Ghost(BASE + "/ghost/", KEY, "v6.0", opener=server)
    result = ghost.save_draft(client, article)
    assert result["status"] == "draft"
    assert result["id"] == POST_ID
    assert result["editor_url"] == f"{BASE}/ghost/#/editor/post/{POST_ID}"
    assert result["updated_at"] == REVISION
    assert server.post["feature_image"] == COVER
    assert server.post["html"].count(FIGURE) == 2
    assert server.post["html"].count(COVER) == 0
    assert server.post["tags"] == [{"name": "Engineering"}, {"name": "AI"}]
    assert [path for _, path, _, _ in server.mutations].count("images/upload/") == 2
    assert server.calls[-1][:2] == ("GET", f"posts/{POST_ID}/")
    count = len(server.mutations)
    with pytest.raises(ghost.GhostError, match="Slug already exists"):
        ghost.save_draft(client, article)
    assert len(server.mutations) == count


def test_update_respects_revision_and_does_not_create(article):
    server = MockGhost()
    client = ghost.Ghost(BASE, KEY, "v6.0", opener=server)
    ghost.save_draft(client, article)
    count = len(server.mutations)
    with pytest.raises(ghost.GhostError, match="revision changed"):
        ghost.save_draft(client, article, POST_ID, "stale")
    assert len(server.mutations) == count
    result = ghost.save_draft(client, article, POST_ID, REVISION)
    assert result["updated_at"] == LATER
    assert len([x for x in server.mutations if x[:2] == ("POST", "posts/")]) == 1
    assert server.mutations[-1][:2] == ("PUT", f"posts/{POST_ID}/")


def test_missing_heading_fails_verification(article):
    server = MockGhost()
    server.lossy = True
    client = ghost.Ghost(BASE, KEY, "v6.0", opener=server)
    with pytest.raises(ghost.GhostError, match=f"{POST_ID}.*headings"):
        ghost.save_draft(client, article)
    assert server.post["status"] == "draft"
    assert server.post["id"] == POST_ID


def test_publish_needs_confirmation_and_revision(article, monkeypatch):
    server = MockGhost()
    client = ghost.Ghost(BASE, KEY, "v6.0", opener=server)
    ghost.save_draft(client, article)
    count = len(server.mutations)
    monkeypatch.setattr(ghost.Ghost, "from_env", lambda: client)
    args = ["publish", "--post-id", POST_ID, "--expected-updated-at", REVISION]
    assert ghost.main(args) == 2
    assert len(server.mutations) == count
    with pytest.raises(ghost.GhostError, match="revision changed"):
        ghost.publish(client, POST_ID, "stale")
    assert len(server.mutations) == count
    assert ghost.main([*args, "--confirm"]) == 0
    assert server.post["status"] == "published"
    assert "newsletter" not in json.loads(server.mutations[-1][3])["posts"][0]
    with pytest.raises(ghost.GhostError, match="non-draft"):
        ghost.save_draft(client, article, POST_ID, LATER)


def test_schedule_normalizes_time_and_checks_remote_status(article):
    server = MockGhost()
    client = ghost.Ghost(BASE, KEY, "v6.0", opener=server)
    ghost.save_draft(client, article)
    future = (datetime.now(UTC) + timedelta(days=2)).isoformat()
    when = ghost.schedule_time(future)
    result = ghost.publish(client, POST_ID, REVISION, when)
    assert result["status"] == "scheduled"
    assert result["published_at"] == when
    with pytest.raises(ghost.GhostError, match="explicit offset"):
        ghost.schedule_time("2035-10-01T08:00:00")
    with pytest.raises(ghost.GhostError, match="future"):
        ghost.schedule_time("2000-01-01T00:00:00Z")


def test_invalid_local_image_and_metadata_stop_before_upload(article):
    meta_path = article.root / "metadata.json"
    meta = json.loads(meta_path.read_text())
    meta["status"] = "published"
    meta_path.write_text(json.dumps(meta))
    with pytest.raises(ghost.GhostError, match="unsupported fields"):
        ghost.Article(article.root, article.post, meta_path)
    del meta["status"]
    meta_path.write_text(json.dumps(meta))
    article.post.write_text("# Title\n\n![Bad](../outside.png)")
    with pytest.raises(ghost.GhostError, match="outside the authorized project"):
        ghost.Article(article.root, article.post, meta_path)


def test_admin_auth_token_and_url():
    header, payload, signature = ghost.token_for(KEY).split(".")

    def decoded(value):
        return json.loads(base64.urlsafe_b64decode(value + "=" * (-len(value) % 4)))

    assert decoded(header) == {"alg": "HS256", "typ": "JWT", "kid": "a" * 24}
    claims = decoded(payload)
    assert claims["aud"] == "/admin/"
    assert claims["exp"] - claims["iat"] == 300
    expected = hmac.new(bytes.fromhex("b" * 64), f"{header}.{payload}".encode(), hashlib.sha256)
    assert signature == ghost.b64(expected.digest())
    with pytest.raises(ghost.GhostError, match="HTTPS"):
        ghost.Ghost("http://blog.example.test", KEY, "v6.0")
    with pytest.raises(ghost.GhostError, match="Invalid GHOST_ADMIN_API_KEY"):
        ghost.Ghost(BASE, "not-a-key", "v6.0")


def build(root, body, **meta):
    post = root / "post.md"
    post.write_text(f"# Title\n\n{body}\n", encoding="utf-8")
    metadata = root / "post.json"
    metadata.write_text(json.dumps({"slug": "post"} | meta), encoding="utf-8")
    return ghost.Article(root, post, metadata)


def connect(server):
    return ghost.Ghost(BASE, KEY, "v6.0", opener=server)


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(
            "1. Run this:\n\n   ```bash\n   npm i\n   ```\n\n2. Then that.", id="code-in-list"
        ),
        pytest.param("- one\n\n  second paragraph\n\n- two", id="two-paragraphs-in-list"),
        pytest.param("- one\n\n  > quoted\n\n- two", id="quote-in-list"),
        pytest.param(f"- one ![Alt]({FIGURE})\n- two", id="image-in-list"),
        pytest.param("> - a\n> - b", id="list-in-quote"),
        pytest.param("> text\n>\n> ```\n> code\n> ```", id="code-in-quote"),
        pytest.param(f"> ![Alt]({FIGURE})", id="image-in-quote"),
        pytest.param(f"[![Alt]({FIGURE})](https://example.com)", id="linked-image"),
        pytest.param(f"## ![Alt]({FIGURE})", id="image-in-heading"),
    ],
)
def test_rejects_nesting_that_ghost_reorders_or_drops(tmp_path, body):
    with pytest.raises(ghost.GhostError, match=r"^Line [3-9]: "):
        build(tmp_path, body)


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(
            "1. Run this:\n\n```bash\nnpm i\n```\n\n2. Then that.", id="code-between-steps"
        ),
        pytest.param("- one\n  - nested\n\n  1. other\n- two", id="nested-lists"),
        pytest.param("- one\n\n- two", id="list-with-blank-lines"),
        pytest.param("> first\n>\n> second [link](https://example.com)", id="paragraphs-in-quote"),
        pytest.param(f"Before ![Alt]({FIGURE}) after.", id="image-in-paragraph"),
        pytest.param(
            f"| a |\n| --- |\n| [![Alt]({FIGURE})](https://example.com) |",
            id="linked-image-in-table",
        ),
    ],
)
def test_accepts_nesting_that_ghost_keeps(tmp_path, body):
    assert ghost.save_draft(connect(MockGhost()), build(tmp_path, body))["status"] == "draft"


def test_update_clears_metadata_that_was_removed(tmp_path):
    server = MockGhost()
    client = connect(server)
    full = {
        "tags": ["AI"],
        "custom_excerpt": "Old excerpt",
        "meta_title": "Old title",
        "meta_description": "Old description",
        "feature_image": COVER,
        "feature_image_alt": "Old alt",
        "feature_image_caption": "Old caption",
    }
    ghost.save_draft(client, build(tmp_path, "Text.", **full))
    assert server.post["custom_excerpt"] == "Old excerpt"
    ghost.save_draft(client, build(tmp_path, "Text."), POST_ID, REVISION)
    assert {key: server.post[key] for key in full} == {
        "tags": [],
        "custom_excerpt": None,
        "meta_title": None,
        "meta_description": None,
        "feature_image": None,
        "feature_image_alt": None,
        "feature_image_caption": None,
    }


def test_update_fails_when_ghost_keeps_removed_metadata(tmp_path):
    class KeepsExcerpt(MockGhost):
        def open(self, request, timeout):
            response = super().open(request, timeout)
            if request.method == "PUT":
                self.post["custom_excerpt"] = "Old excerpt"
            return response

    client = connect(KeepsExcerpt())
    ghost.save_draft(client, build(tmp_path, "Text.", custom_excerpt="Old excerpt"))
    with pytest.raises(ghost.GhostError, match="custom_excerpt"):
        ghost.save_draft(client, build(tmp_path, "Text."), POST_ID, REVISION)


def draft_args(article, *extra):
    metadata = article.post.with_suffix(".json")
    paths = ["--root", str(article.root), "--post", str(article.post), "--metadata", str(metadata)]
    return ["draft", *paths, *extra]


def test_dry_run_shows_what_an_update_clears(tmp_path, capsys):
    article = build(tmp_path, "Text.", tags=["AI"])
    update = ["--post-id", POST_ID, "--expected-updated-at", REVISION, "--dry-run"]
    assert ghost.main(draft_args(article, *update)) == 0
    post = json.loads(capsys.readouterr().out)["post"]
    assert post["custom_excerpt"] is None and post["feature_image"] is None
    assert post["tags"] == [{"name": "AI"}]
    assert ghost.main(draft_args(article, "--dry-run")) == 0
    assert "custom_excerpt" not in json.loads(capsys.readouterr().out)["post"]


@pytest.mark.parametrize(("post_id", "revision"), [("", ""), ("", REVISION), (POST_ID, "")])
def test_update_with_an_empty_id_or_revision_changes_nothing(
    tmp_path, monkeypatch, post_id, revision
):
    server = MockGhost()
    monkeypatch.setattr(ghost.Ghost, "from_env", lambda: connect(server))
    article = build(tmp_path, "Text.")
    update = ["--post-id", post_id, "--expected-updated-at", revision]
    assert ghost.main(draft_args(article, *update)) == 2
    with pytest.raises(ghost.GhostError):
        ghost.save_draft(connect(server), article, post_id, revision)
    assert server.mutations == []


def test_inspect_reports_an_empty_post_id(monkeypatch, capsys):
    monkeypatch.setattr(ghost.Ghost, "from_env", lambda: connect(MockGhost()))
    assert ghost.main(["inspect", "--post-id", ""]) == 2
    assert "post ID" in capsys.readouterr().err


@pytest.mark.parametrize("site_url", [f"{BASE}/", "https://www.example.test/", f"{BASE}/blog/"])
def test_links_to_the_same_site_pass_verification(tmp_path, site_url):
    server = MockGhost()
    server.site_url = site_url
    body = f"[Older post](/older-post/), [home]({site_url.rstrip('/')}) and [below](#part)."
    assert ghost.save_draft(connect(server), build(tmp_path, body))["status"] == "draft"


def test_changed_link_fails_verification(tmp_path):
    class ChangesLink(MockGhost):
        def open(self, request, timeout):
            response = super().open(request, timeout)
            if request.method == "POST":
                self.post["html"] = self.post["html"].replace("/older-post/", "/other/")
            return response

    with pytest.raises(ghost.GhostError, match="links"):
        ghost.save_draft(connect(ChangesLink()), build(tmp_path, "[Older post](/older-post/)"))


@pytest.mark.parametrize("target", ["other-post.md", "../notes/a.pdf", "assets/data.csv#top", ""])
def test_rejects_links_to_local_files(tmp_path, target):
    with pytest.raises(ghost.GhostError, match="published URL"):
        build(tmp_path, f"See [this]({target}).")


def test_rejects_local_avif_images(tmp_path):
    (tmp_path / "cover.avif").write_bytes(b"avif")
    with pytest.raises(ghost.GhostError, match="Unsupported image format"):
        build(tmp_path, "![Alt](cover.avif)")


@pytest.mark.parametrize(
    ("name", "content_type"), [("a.webp", b"image/webp"), ("a.JPG", b"image/jpeg")]
)
def test_image_type_does_not_depend_on_the_computer(tmp_path, monkeypatch, name, content_type):
    # Python before 3.13 does not know WebP when the system has no list of file types.
    monkeypatch.setattr("mimetypes.guess_type", lambda *args, **kwargs: (None, None))
    (tmp_path / name).write_bytes(b"image")
    server = MockGhost()
    connect(server).upload(tmp_path / name)
    assert b"Content-Type: " + content_type + b"\r\n" in server.mutations[0][3]


class Refuses:
    """Answer every request with one HTTP error."""

    def __init__(self, code, headers, body):
        self.answer = code, headers, body

    def open(self, request, timeout):
        code, headers, body = self.answer
        raise HTTPError(request.full_url, code, "Refused", headers, io.BytesIO(body))


def test_error_includes_the_reason_from_ghost():
    context = "Value in [posts.custom_excerpt] exceeds maximum length of 300 characters."
    body = json.dumps({"errors": [{"message": "Validation error.", "context": context}]}).encode()
    with pytest.raises(ghost.GhostError) as caught:
        connect(Refuses(422, {}, body)).get(POST_ID)
    assert "HTTP 422" in str(caught.value)
    assert f"Validation error. {context}" in str(caught.value)


def test_redirect_error_names_the_new_address():
    target = "https://blog.ghost.example.test/ghost/api/admin/"
    with pytest.raises(ghost.GhostError, match="GHOST_ADMIN_URL") as caught:
        connect(Refuses(301, {"Location": target}, b"")).get(POST_ID)
    assert target in str(caught.value)


@pytest.mark.parametrize("body", [b"", b"<html>Bad gateway</html>", b'{"errors": [null]}', b"[]"])
def test_error_without_a_readable_reason_still_reports_the_status(body):
    with pytest.raises(ghost.GhostError, match="HTTP 502"):
        connect(Refuses(502, {}, body)).get(POST_ID)
