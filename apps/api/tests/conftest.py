"""Test configuration and fixtures."""

import pytest
from fastapi.testclient import TestClient

from ai_editor.main import app


@pytest.fixture
def client() -> TestClient:
    """Create test client."""
    return TestClient(app)

