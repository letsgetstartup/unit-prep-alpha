"""Tests for security headers and middleware."""
from __future__ import annotations


def test_security_headers(client):
    res = client.get("/health")
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("X-XSS-Protection") == "1; mode=block"
    assert "Content-Security-Policy" in res.headers


def test_request_id_header(client):
    res = client.get("/health")
    assert "X-Request-ID" in res.headers
    assert len(res.headers["X-Request-ID"]) == 8


def test_csp_blocks_frames(client):
    res = client.get("/health")
    csp = res.headers.get("Content-Security-Policy", "")
    assert "frame-ancestors 'none'" in csp


def test_locales_endpoint(client):
    res = client.get("/api/v1/locales")
    assert res.status_code == 200
    data = res.json()
    assert "en" in data["locales"]
    assert "he" in data["locales"]
