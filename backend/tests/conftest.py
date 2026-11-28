import pytest
from app.config import Settings
from app.main import create_app
from fastapi.testclient import TestClient


@pytest.fixture
def app(tmp_path):
    return create_app(Settings(database_path=tmp_path / "test.sqlite"))


@pytest.fixture
def client(app):
    with TestClient(app) as client:
        yield client
