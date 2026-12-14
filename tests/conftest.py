import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.fake_supabase import FakeAuthServer


@pytest.fixture
def server():
    return FakeAuthServer()


@pytest.fixture
def client(server):
    with TestClient(create_app(supabase_factory=server.factory)) as test_client:
        yield test_client


@pytest.fixture
def registered(client):
    client.post("/auth/signup", json={"email": "test@example.com", "password": "password123"})
    return {"email": "test@example.com", "password": "password123"}


@pytest.fixture
def token(client, registered):
    return client.post("/auth/login", json=registered).json()["access_token"]
