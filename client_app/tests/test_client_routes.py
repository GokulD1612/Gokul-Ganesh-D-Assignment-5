def test_login_page_renders(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert b"Sign in" in response.data


def test_protected_dashboard_redirects_logged_out_user(client):
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_logout_clears_session(client):
    with client.session_transaction() as session:
        session["access_token"] = "test-token"
        session["user"] = {"id": 2, "role": "Employee", "full_name": "Test Employee"}
        session["csrf_token"] = "test-csrf"

    response = client.post("/logout", headers={"X-CSRF-Token": "test-csrf"})
    assert response.status_code == 200

    with client.session_transaction() as session:
        assert "access_token" not in session
        assert "user" not in session


def test_authenticated_dashboard_renders_role(client):
    with client.session_transaction() as session:
        session["access_token"] = "test-token"
        session["user"] = {"id": 2, "role": "Employee", "full_name": "Test Employee"}
        session["csrf_token"] = "test-csrf"

    response = client.get("/dashboard")
    assert response.status_code == 200
    assert b"My Leave Dashboard" in response.data


def test_login_rejects_invalid_csrf(client):
    response = client.post("/login", json={"email": "employee@example.com", "password": "wrong"}, headers={"X-CSRF-Token": "wrong"})
    assert response.status_code == 403


def test_login_accepts_matching_json_csrf_token(client):
    client.get("/login")
    with client.session_transaction() as session:
        csrf_token = session["csrf_token"]

    response = client.post("/login", json={
        "email": "employee@example.com",
        "password": "Employee123!",
        "csrf_token": csrf_token,
    })
    assert response.status_code in (200, 502)
