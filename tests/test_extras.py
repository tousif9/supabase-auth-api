"""Optional extras: refresh tokens, a real 403 and brute-force protection."""

from fastapi.testclient import TestClient

from app.main import create_app
from app.rate_limit import MAX_FAILURES, WINDOW_SECONDS, LoginLimiter


# ---------- POST /auth/refresh ----------

def test_refresh_returns_a_new_working_access_token(client, registered):
    login = client.post("/auth/login", json=registered).json()
    response = client.post("/auth/refresh", json={"refresh_token": login["refresh_token"]})
    assert response.status_code == 200
    new = response.json()
    assert new["access_token"] != login["access_token"]
    assert client.get("/protected/profile", headers={"Authorization": f"Bearer {new['access_token']}"}).status_code == 200


def test_refresh_token_works_only_once(client, registered):
    refresh_token = client.post("/auth/login", json=registered).json()["refresh_token"]
    assert client.post("/auth/refresh", json={"refresh_token": refresh_token}).status_code == 200
    second = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert second.status_code == 401
    assert second.json() == {"error": "Invalid or expired refresh token"}


def test_refresh_without_a_token_returns_400(client):
    response = client.post("/auth/refresh", json={})
    assert response.status_code == 400
    assert response.json() == {"error": "refresh_token is required"}


# ---------- GET /protected/admin ----------

def test_admin_route_gives_403_to_a_normal_user(client, token):
    response = client.get("/protected/admin", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
    assert response.json() == {"error": "Admins only"}


def test_admin_route_gives_401_to_a_stranger(client):
    assert client.get("/protected/admin").status_code == 401


def test_admin_route_lets_an_admin_in(client, server, token):
    server.users["test@example.com"]["user"].app_metadata["role"] = "admin"
    response = client.get("/protected/admin", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json() == {"message": "Hello admin test@example.com"}


def test_user_metadata_role_does_not_make_an_admin(client, server, token):
    server.users["test@example.com"]["user"].user_metadata["role"] = "admin"  # users can edit this themselves
    assert client.get("/protected/admin", headers={"Authorization": f"Bearer {token}"}).status_code == 403


# ---------- 429 on POST /auth/login ----------

class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def limited_client(server, clock):
    return TestClient(create_app(supabase_factory=server.factory, login_limiter=LoginLimiter(clock)))


def test_login_returns_429_after_too_many_failures(server):
    clock = Clock()
    with limited_client(server, clock) as client:
        client.post("/auth/signup", json={"email": "test@example.com", "password": "password123"})
        wrong = {"email": "test@example.com", "password": "wrong-password"}
        for _ in range(MAX_FAILURES):
            assert client.post("/auth/login", json=wrong).status_code == 401
        blocked = client.post("/auth/login", json={"email": "test@example.com", "password": "password123"})
        assert blocked.status_code == 429  # even the right password waits
        assert blocked.json() == {"error": "Too many failed login attempts. Try again in 15 minutes."}
        assert blocked.headers["retry-after"] == str(WINDOW_SECONDS)


def test_login_works_again_after_the_window(server):
    clock = Clock()
    with limited_client(server, clock) as client:
        client.post("/auth/signup", json={"email": "test@example.com", "password": "password123"})
        for _ in range(MAX_FAILURES):
            client.post("/auth/login", json={"email": "test@example.com", "password": "nope"})
        clock.now += WINDOW_SECONDS + 1
        response = client.post("/auth/login", json={"email": "test@example.com", "password": "password123"})
        assert response.status_code == 200


def test_a_successful_login_clears_the_count(server):
    clock = Clock()
    with limited_client(server, clock) as client:
        client.post("/auth/signup", json={"email": "test@example.com", "password": "password123"})
        for _ in range(MAX_FAILURES - 1):
            client.post("/auth/login", json={"email": "test@example.com", "password": "nope"})
        assert client.post("/auth/login", json={"email": "test@example.com", "password": "password123"}).status_code == 200
        for _ in range(MAX_FAILURES - 1):
            assert client.post("/auth/login", json={"email": "test@example.com", "password": "nope"}).status_code == 401


def test_the_limit_is_per_email(server):
    clock = Clock()
    with limited_client(server, clock) as client:
        client.post("/auth/signup", json={"email": "b@example.com", "password": "password123"})
        for _ in range(MAX_FAILURES):
            client.post("/auth/login", json={"email": "a@example.com", "password": "nope"})
        assert client.post("/auth/login", json={"email": "b@example.com", "password": "password123"}).status_code == 200
