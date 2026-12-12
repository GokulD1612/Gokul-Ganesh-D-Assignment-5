def test_employee_cannot_read_another_leave(client, auth_headers, leave):
    response = client.get(f"/api/leaves/{leave}", headers=auth_headers["employee2"])
    assert response.status_code == 404


def test_employee_cannot_update_another_leave(client, auth_headers, leave):
    response = client.patch(f"/api/leaves/{leave}", headers=auth_headers["employee2"], json={
        "leave_type": "Sick", "start_date": "2026-12-20", "end_date": "2026-12-21", "reason": "Ill"
    })
    assert response.status_code == 404


def test_employee_cannot_decide_leave(client, auth_headers, leave):
    response = client.patch(f"/api/leaves/{leave}/decision", headers=auth_headers["employee"], json={"status": "Approved"})
    assert response.status_code == 403


def test_admin_can_view_all_and_decide_pending_leave(client, auth_headers, leave):
    list_response = client.get("/api/leaves", headers=auth_headers["admin"])
    assert list_response.status_code == 200
    assert len(list_response.get_json()["items"]) == 1

    decide_response = client.patch(f"/api/leaves/{leave}/decision", headers=auth_headers["admin"], json={
        "status": "Approved", "admin_comment": "Approved for testing"
    })
    assert decide_response.status_code == 200
    assert decide_response.get_json()["leave"]["status"] == "Approved"


def test_admin_cannot_cancel_employee_leave(client, auth_headers, leave):
    response = client.delete(f"/api/leaves/{leave}", headers=auth_headers["admin"])
    assert response.status_code == 403


def test_employee_cannot_change_status_through_update(client, auth_headers, leave):
    response = client.patch(f"/api/leaves/{leave}", headers=auth_headers["employee"], json={
        "leave_type": "Casual", "start_date": "2026-12-20", "end_date": "2026-12-22", "reason": "Changed",
        "status": "Approved", "admin_comment": "Forged"
    })
    assert response.status_code == 200
    assert response.get_json()["leave"]["status"] == "Pending"
