LOCKED = {("/protected/profile", "get"), ("/protected/dashboard", "get"), ("/protected/admin", "get"), ("/auth/logout", "post")}
OPEN = {("/auth/signup", "post"), ("/auth/login", "post"), ("/auth/refresh", "post"), ("/public/info", "get")}


def test_swagger_has_a_bearer_jwt_scheme(client):
    schemes = client.get("/openapi.json").json()["components"]["securitySchemes"]
    assert schemes == {"HTTPBearer": {
        "type": "http", "scheme": "bearer", "bearerFormat": "JWT",
        "description": "Paste the access_token from POST /auth/login (without the word Bearer).",
    }}


def test_only_protected_routes_show_a_padlock(client):
    paths = client.get("/openapi.json").json()["paths"]
    for path, method in LOCKED:
        assert paths[path][method].get("security") == [{"HTTPBearer": []}], path
    for path, method in OPEN:
        assert "security" not in paths[path][method], path


def test_docs_never_promise_a_422(client):
    assert '"422"' not in client.get("/openapi.json").text


def test_docs_page_is_served(client):
    assert client.get("/docs").status_code == 200
