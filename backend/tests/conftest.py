import os

import pytest

# Os testes medem lógica, não a espera sintética do provider mock.
os.environ["MOCK_LATENCY_MS"] = "0"

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture
def app(tmp_path):
    return create_app(
        Settings(database_path=tmp_path / "test.sqlite", password_iterations=1000)
    )


@pytest.fixture
def client(app):
    with TestClient(app) as client:
        yield client
