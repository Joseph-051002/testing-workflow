"""Run against the local demo server or a compatible explicitly configured target."""

import os

import pytest
import requests
from jsonschema import validate


BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:8765").rstrip("/")


@pytest.mark.api
@pytest.mark.smoke
def test_health():
    response = requests.get(f"{BASE_URL}/health", timeout=5)
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.api
def test_items_contract():
    response = requests.get(f"{BASE_URL}/items", timeout=5)
    assert response.status_code == 200
    validate(response.json(), {
        "type": "object",
        "required": ["items"],
        "properties": {"items": {"type": "array", "items": {
            "type": "object", "required": ["id", "name"],
            "properties": {"id": {"type": "integer"}, "name": {"type": "string"}}
        }}},
    })
