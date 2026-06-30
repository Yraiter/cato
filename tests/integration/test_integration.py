"""End-to-end integration tests for the two-service environment.

These validate that **now-time-service (Service B)** really talks to
**epoch-service (Service A)** — i.e. service-to-service communication works.

The services are expected to be already running (e.g. ``make up`` /
``docker compose up``). URLs are configurable via environment variables:

    NOW_URL    default http://localhost:8080   (now-time-service)
    EPOCH_URL  default http://localhost:8081   (epoch-service)

The module uses only the Python standard library, so it can run as a plain
script (``python3 tests/integration/test_integration.py``) or under pytest.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime

NOW_URL = os.environ.get("NOW_URL", "http://localhost:8080").rstrip("/")
EPOCH_URL = os.environ.get("EPOCH_URL", "http://localhost:8081").rstrip("/")


def _get_json(url: str, timeout: float = 5.0) -> dict:
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def _post_json(url: str, payload: dict, timeout: float = 5.0) -> dict:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def wait_for_services(retries: int = 30, delay: float = 2.0) -> None:
    """Block until both services answer, or raise after the retry budget."""
    last_err: Exception | None = None
    for _ in range(retries):
        try:
            _get_json(f"{EPOCH_URL}/health")
            _get_json(f"{NOW_URL}/now")
            return
        except (urllib.error.URLError, OSError, ConnectionError) as err:
            last_err = err
            time.sleep(delay)
    raise RuntimeError(
        f"Services not reachable (NOW_URL={NOW_URL}, EPOCH_URL={EPOCH_URL}): {last_err}"
    )


def test_epoch_service_converts_known_date():
    """Service A directly: the documented example must convert correctly."""
    body = _post_json(f"{EPOCH_URL}/epoch", {"date": "2026-06-15T10:00:00Z"})
    assert body == {"epoch": 1781517600}


def test_now_service_returns_message():
    """Service B returns the 'now is <epoch>' message shape."""
    body = _get_json(f"{NOW_URL}/now")
    assert "message" in body
    assert re.fullmatch(r"now is \d+", body["message"]), body


def test_now_service_uses_epoch_service():
    """The crux of the integration: the epoch embedded in /now's response is a
    plausible 'current time' epoch, proving Service B successfully called
    Service A (rather than erroring or returning a placeholder).

    We bound it between a timestamp taken just before the call and one taken
    just after (plus a small margin), and we independently confirm Service A
    converts that same instant identically.
    """
    before = int(datetime.now(UTC).timestamp())
    body = _get_json(f"{NOW_URL}/now")
    after = int(datetime.now(UTC).timestamp())

    epoch_from_now = int(body["message"].removeprefix("now is "))

    # Allow a generous margin for clock differences / request latency.
    assert before - 5 <= epoch_from_now <= after + 5, (
        f"epoch {epoch_from_now} not within [{before - 5}, {after + 5}]"
    )

    # Cross-check: feeding that instant back through Service A yields the same value.
    iso = datetime.fromtimestamp(epoch_from_now, UTC).isoformat().replace("+00:00", "Z")
    echoed = _post_json(f"{EPOCH_URL}/epoch", {"date": iso})
    assert echoed["epoch"] == epoch_from_now


def _main() -> int:
    print(f"Waiting for services NOW_URL={NOW_URL} EPOCH_URL={EPOCH_URL} ...")
    wait_for_services()
    tests = [
        test_epoch_service_converts_known_date,
        test_now_service_returns_message,
        test_now_service_uses_epoch_service,
    ]
    failures = 0
    for t in tests:
        try:
            t()
            print(f"  PASS  {t.__name__}")
        except Exception as err:  # noqa: BLE001 - script-mode reporting
            failures += 1
            print(f"  FAIL  {t.__name__}: {err}")
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(_main())
