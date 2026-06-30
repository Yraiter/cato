"""Pytest setup for the integration suite: wait for both services to be up
before any test runs."""

import pytest

from test_integration import wait_for_services


@pytest.fixture(scope="session", autouse=True)
def _ensure_services_up():
    wait_for_services()
