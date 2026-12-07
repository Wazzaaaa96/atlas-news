import pytest
from pipeline import net


class FakeResp:
    def __init__(self, chunks, length=None):
        self.chunks, self.headers, self.closed = chunks, ({"Content-Length": str(length)} if length else {}), False
    def raise_for_status(self): pass
    def iter_content(self, n): yield from self.chunks
    def close(self): self.closed = True
    content = property(lambda self: self._content)


def test_rejects_non_http():
    with pytest.raises(ValueError):
        net.get("file:///etc/passwd")


def test_caps_size(monkeypatch):
    monkeypatch.setattr(net.requests, "get", lambda *a, **k: FakeResp([b"x" * 600, b"x" * 600]))
    with pytest.raises(net.TooLarge):
        net.get("https://example.com/feed", max_bytes=1000)


def test_rejects_declared_oversize(monkeypatch):
    monkeypatch.setattr(net.requests, "get", lambda *a, **k: FakeResp([b"x"], length=10_000))
    with pytest.raises(net.TooLarge):
        net.get("https://example.com/feed", max_bytes=1000)


def test_returns_body(monkeypatch):
    monkeypatch.setattr(net.requests, "get", lambda *a, **k: FakeResp([b"ab", b"cd"]))
    assert net.get("https://example.com/feed").content == b"abcd"
