"""Tests for keep_alive HTTP server."""

import time
import urllib.request
import json
import socket
from keep_alive import keep_alive


def get_free_port() -> int:
    """Find an available port on localhost."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def test_keep_alive_endpoints():
    port = get_free_port()
    thread = keep_alive(host="127.0.0.1", port=port)
    assert thread.is_alive()

    # Give the thread a moment to bind and listen
    time.sleep(0.2)

    # 1. Test GET /
    url_root = f"http://127.0.0.1:{port}/"
    req_root = urllib.request.Request(url_root, method="GET")
    with urllib.request.urlopen(req_root, timeout=3) as resp:
        assert resp.status == 200
        body = resp.read().decode("utf-8")
        assert "Daily Bible Verse Bot" in body
        assert resp.headers.get("Content-Type") == "text/html; charset=utf-8"

    # 2. Test GET /health
    url_health = f"http://127.0.0.1:{port}/health"
    req_health = urllib.request.Request(url_health, method="GET")
    with urllib.request.urlopen(req_health, timeout=3) as resp:
        assert resp.status == 200
        data = json.loads(resp.read().decode("utf-8"))
        assert data.get("status") == "healthy"
        assert data.get("alive") is True
        assert resp.headers.get("Content-Type") == "application/json"

    # 3. Test HEAD /
    req_head = urllib.request.Request(url_root, method="HEAD")
    with urllib.request.urlopen(req_head, timeout=3) as resp:
        assert resp.status == 200
        assert resp.read() == b""
