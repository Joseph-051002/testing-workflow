"""Minimal API fixture; target must come from the current task."""

import os

import pytest


@pytest.fixture(scope="session")
def base_url():
    return os.environ.get("API_BASE_URL", "http://127.0.0.1:8765").rstrip("/")

