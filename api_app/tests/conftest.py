import pytest

from api_app.app import create_app
from api_app.app.config import TestingConfig
from api_app.app.extensions import db
from api_app.app.models import Employee, LeaveRequest


@pytest.fixture(scope="function")
def app():
    application = create_app(TestingConfig)
    with application.app_context():
        db.drop_all()
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def users(app):
    with app.app_context():
        admin = Employee(full_name="Test Admin", email="admin@example.com", role="Admin", is_active=True)
        admin.set_password("Admin123!")
        employee = Employee(full_name="Test Employee", email="employee@example.com", role="Employee", is_active=True)
        employee.set_password("Employee123!")
        employee2 = Employee(full_name="Second Employee", email="employee2@example.com", role="Employee", is_active=True)
        employee2.set_password("Employee123!")
        db.session.add_all([admin, employee, employee2])
        db.session.commit()
        return {"admin": admin.id, "employee": employee.id, "employee2": employee2.id}


@pytest.fixture
def auth_headers(client, users):
    def login(email, password):
        response = client.post("/api/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200
        return {"Authorization": f"Bearer {response.get_json()['access_token']}"}

    return {
        "admin": login("admin@example.com", "Admin123!"),
        "employee": login("employee@example.com", "Employee123!"),
        "employee2": login("employee2@example.com", "Employee123!"),
    }


@pytest.fixture
def leave(app, users):
    from datetime import date
    with app.app_context():
        request = LeaveRequest(
            employee_id=users["employee"], leave_type="Casual",
            start_date=date(2026, 12, 20), end_date=date(2026, 12, 22),
            reason="Personal work", status="Pending",
        )
        db.session.add(request)
        db.session.commit()
        return request.id
