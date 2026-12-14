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
