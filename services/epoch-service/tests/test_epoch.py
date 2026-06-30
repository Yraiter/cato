"""Unit/contract tests for the Epoch Service."""

from fastapi.testclient import TestClient

from app.config import load_config
from app.main import app

config = load_config()
client = TestClient(app)


def test_known_date_returns_expected_epoch():
    """The example from the assignment must map to its documented epoch."""
    resp = client.post(config.epoch_path, json={"date": "2026-06-15T10:00:00Z"})
    assert resp.status_code == 200
    assert resp.json() == {"epoch": 1781517600}


def test_offset_timezone_is_respected():
    """A +02:00 offset is two hours earlier in UTC than the Z value."""
    resp = client.post(config.epoch_path, json={"date": "2026-06-15T12:00:00+02:00"})
    assert resp.status_code == 200
    assert resp.json()["epoch"] == 1781517600


def test_naive_datetime_is_treated_as_utc():
    resp = client.post(config.epoch_path, json={"date": "2026-06-15T10:00:00"})
    assert resp.status_code == 200
    assert resp.json()["epoch"] == 1781517600


def test_epoch_zero():
    resp = client.post(config.epoch_path, json={"date": "1970-01-01T00:00:00Z"})
    assert resp.status_code == 200
    assert resp.json()["epoch"] == 0


def test_invalid_date_returns_400_with_clear_message():
    resp = client.post(config.epoch_path, json={"date": "not-a-date"})
    assert resp.status_code == 400
    body = resp.json()
    assert "error" in body
    assert "Invalid date format" in body["error"]


def test_missing_date_field_returns_400():
    resp = client.post(config.epoch_path, json={"not_date": "x"})
    assert resp.status_code == 400
    assert "error" in resp.json()


def test_empty_body_returns_400():
    resp = client.post(config.epoch_path, content=b"", headers={})
    assert resp.status_code == 400
    assert "error" in resp.json()


def test_health_endpoint():
    resp = client.get(config.health_path)
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
