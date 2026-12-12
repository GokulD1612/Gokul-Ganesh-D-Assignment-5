def test_valid_login(client, users):
    response = client.post("/api/auth/login", json={"email": "employee@example.com", "password": "Employee123!"})
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["access_token"]
    assert payload["user"]["role"] == "Employee"


def test_invalid_login(client, users):
    response = client.post("/api/auth/login", json={"email": "employee@example.com", "password": "wrong"})
    assert response.status_code == 401
    assert "access_token" not in response.get_json()


def test_me_requires_valid_token(client, users):
    assert client.get("/api/auth/me").status_code == 401


def test_me_returns_authenticated_user(client, auth_headers):
    response = client.get("/api/auth/me", headers=auth_headers["employee"])
    assert response.status_code == 200
    assert response.get_json()["user"]["email"] == "employee@example.com"
