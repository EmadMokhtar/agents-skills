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

    def open(self, request, timeout):
        parsed = urlsplit(request.full_url)
        method = request.method
        path = parsed.path.removeprefix("/ghost/api/admin/")
        self.calls.append((method, path, parsed.query, request.data))
        assert timeout == 45
        assert parsed.hostname == "blog.example.test"
        assert request.get_header("Authorization").startswith("Ghost ")
        assert request.get_header("Accept-version") == "v6.0"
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
