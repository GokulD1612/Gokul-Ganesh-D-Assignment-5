def test_employee_can_create_leave(client, auth_headers):
    response = client.post("/api/leaves", headers=auth_headers["employee"], json={
        "leave_type": "Casual", "start_date": "2026-12-20", "end_date": "2026-12-22", "reason": "Personal work"
    })
    assert response.status_code == 201
    assert response.get_json()["leave"]["status"] == "Pending"


def test_employee_list_contains_only_own_requests(client, auth_headers, leave):
    response = client.get("/api/leaves", headers=auth_headers["employee"])
    assert response.status_code == 200
    items = response.get_json()["items"]
    assert len(items) == 1
    assert items[0]["employee_id"] == 2


def test_invalid_date_range_rejected(client, auth_headers):
    response = client.post("/api/leaves", headers=auth_headers["employee"], json={
        "leave_type": "Sick", "start_date": "2026-12-22", "end_date": "2026-12-20", "reason": "Ill"
    })
    assert response.status_code == 400


def test_missing_field_rejected(client, auth_headers):
    response = client.post("/api/leaves", headers=auth_headers["employee"], json={"leave_type": "Sick"})
    assert response.status_code == 400


def test_owner_can_update_pending_leave(client, auth_headers, leave):
    response = client.patch(f"/api/leaves/{leave}", headers=auth_headers["employee"], json={
        "leave_type": "Annual", "start_date": "2026-12-21", "end_date": "2026-12-23", "reason": "Travel"
    })
    assert response.status_code == 200
    assert response.get_json()["leave"]["leave_type"] == "Annual"
