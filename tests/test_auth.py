import pytest

CREDS = {"email": "test@example.com", "password": "password123"}


# ---------- POST /auth/signup ----------

def test_signup_returns_201_and_the_user(client):
    response = client.post("/auth/signup", json=CREDS)
    assert response.status_code == 201
    user = response.json()["user"]
    assert user["email"] == "test@example.com"
    assert user["id"]
    assert "password" not in str(response.json())


@pytest.mark.parametrize("body", [
    {"email": "test@example.com"},
    {"password": "password123"},
    {},
    {"email": "", "password": "password123"},
    {"email": "test@example.com", "password": "   "},
])
def test_signup_missing_field_returns_400(client, body):
    response = client.post("/auth/signup", json=body)
    assert response.status_code == 400
    assert response.json() == {"error": "Email and password are required"}


def test_signup_with_non_json_body_returns_400(client):
    response = client.post("/auth/signup", content="not json", headers={"Content-Type": "application/json"})
    assert response.status_code == 400
    assert "error" in response.json()


def test_signup_twice_returns_400_with_supabase_message(client):
    client.post("/auth/signup", json=CREDS)
    response = client.post("/auth/signup", json=CREDS)
    assert response.status_code == 400
    assert response.json() == {"error": "User already registered"}


def test_signup_weak_password_returns_400(client):
    response = client.post("/auth/signup", json={"email": "a@b.com", "password": "123"})
    assert response.status_code == 400
    assert "at least 6" in response.json()["error"]


def test_signup_when_supabase_is_down_returns_503(client, server):
    server.down = True
    response = client.post("/auth/signup", json=CREDS)
    assert response.status_code == 503
    assert "unavailable" in response.json()["error"]


# ---------- POST /auth/login ----------

def test_login_returns_200_with_tokens(client, registered):
    response = client.post("/auth/login", json=registered)
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body["access_token"], str) and body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "test@example.com"


def test_login_missing_field_returns_400(client):
    response = client.post("/auth/login", json={"email": "test@example.com"})
    assert response.status_code == 400
    assert response.json() == {"error": "Email and password are required"}


def test_login_wrong_password_returns_401(client, registered):
    response = client.post("/auth/login", json={"email": registered["email"], "password": "wrong-password"})
    assert response.status_code == 401
    assert response.json() == {"error": "Invalid login credentials"}


def test_login_unknown_email_gets_the_same_401(client):
    response = client.post("/auth/login", json={"email": "nobody@example.com", "password": "password123"})
    assert response.status_code == 401
    assert response.json() == {"error": "Invalid login credentials"}


def test_login_when_supabase_is_down_returns_503(client, registered, server):
    server.down = True
    assert client.post("/auth/login", json=registered).status_code == 503
