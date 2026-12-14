import pytest

from app.routes.protected import extract_bearer_token


def test_public_info_needs_no_token(client):
    response = client.get("/public/info")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome stranger! This info is public."}


@pytest.mark.parametrize("header", [
    None,                    # no header at all
    "",                      # empty header
    "Bearer",                # scheme but no token
    "Bearer ",               # scheme, a space, no token
    "abc.def.ghi",           # token without the Bearer prefix
    "Basic dXNlcjpwYXNz",    # wrong scheme
    "Bearer one two",        # too many parts
])
def test_profile_without_a_proper_bearer_token_returns_401(client, header):
    headers = {} if header is None else {"Authorization": header}
    response = client.get("/protected/profile", headers=headers)
    assert response.status_code == 401
    assert response.json() == {"error": "Access token required"}
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("header,expected", [
    ("Bearer abc", "abc"),
    ("bearer abc", "abc"),
    ("  Bearer   abc  ", "abc"),
    ("abc", None),
    (None, None),
])
def test_extract_bearer_token(header, expected):
    assert extract_bearer_token(header) == expected


def test_profile_with_a_valid_token_returns_200_and_safe_user_data(client, token):
    response = client.get("/protected/profile", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "test@example.com"
    assert body["id"]
    assert body["created_at"].startswith("2026-12-14")
    assert set(body) == {"id", "email", "created_at"}


def test_profile_with_a_tampered_token_returns_401(client, token):
    tampered = token[:-1] + ("X" if token[-1] != "X" else "Y")
    response = client.get("/protected/profile", headers={"Authorization": f"Bearer {tampered}"})
    assert response.status_code == 401
    assert response.json() == {"error": "Invalid or expired token"}


def test_profile_with_a_made_up_token_returns_401(client):
    response = client.get("/protected/profile", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401
    assert response.json() == {"error": "Invalid or expired token"}


def test_profile_when_supabase_is_down_returns_503(client, token, server):
    server.down = True
    response = client.get("/protected/profile", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 503
