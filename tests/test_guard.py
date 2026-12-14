"""The guard is shared: every protected route must behave the same way."""

import pytest

PROTECTED = [("get", "/protected/profile"), ("get", "/protected/dashboard"), ("post", "/auth/logout")]


@pytest.mark.parametrize("method,path", PROTECTED)
def test_every_protected_route_rejects_a_missing_token(client, method, path):
    response = getattr(client, method)(path)
    assert response.status_code == 401
    assert response.json() == {"error": "Access token required"}


@pytest.mark.parametrize("method,path", PROTECTED)
def test_every_protected_route_rejects_a_bad_token(client, method, path):
    response = getattr(client, method)(path, headers={"Authorization": "Bearer forged.token.value"})
    assert response.status_code == 401
    assert response.json() == {"error": "Invalid or expired token"}


def test_dashboard_permits_a_valid_token(client, token):
    response = client.get("/protected/dashboard", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["message"] == "Welcome to your dashboard, test@example.com"


def test_logout_returns_204_with_no_body(client, token):
    response = client.post("/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 204
    assert response.content == b""


def test_the_same_token_is_rejected_after_logout(client, token):
    auth = {"Authorization": f"Bearer {token}"}
    assert client.post("/auth/logout", headers=auth).status_code == 204
    # In the fake, logout revokes the token. Against real Supabase, the README's
    # "real logout test" records what actually happens.
    assert client.get("/protected/profile", headers=auth).status_code == 401


def test_logging_out_one_session_keeps_the_other(client, registered):
    first = client.post("/auth/login", json=registered).json()["access_token"]
    second = client.post("/auth/login", json=registered).json()["access_token"]
    client.post("/auth/logout", headers={"Authorization": f"Bearer {first}"})
    assert client.get("/protected/profile", headers={"Authorization": f"Bearer {second}"}).status_code == 200
