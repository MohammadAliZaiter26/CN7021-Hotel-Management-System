"""HTTP tests: require Flask and Werkzeug; run after pip install -r requirements.txt."""
from datetime import date, timedelta
from decimal import Decimal
import pytest
pytest.importorskip("flask", reason="Install requirements.txt to run Flask route tests")
from sqlalchemy import select
from werkzeug.security import generate_password_hash
from hotel.models import Room, User, Booking
from hotel.web import create_app


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SECRET_KEY": "only-for-tests", "DATABASE_URL": "sqlite://"})
    with app.extensions["hotel_session_factory"]() as db:
        db.add_all([
            User(name="Customer", email="guest@example.com", password_hash=generate_password_hash("customerpass123"), role="customer"),
            User(name="Reception", email="reception@example.com", password_hash=generate_password_hash("receptionpass123"), role="receptionist"),
            User(name="Admin", email="admin@example.com", password_hash=generate_password_hash("adminpassword123"), role="admin"),
            Room(number="101", room_type="Standard", capacity=2, nightly_rate=Decimal("100.00"), description="Test room"),
        ])
        db.commit()
    yield app
    app.extensions["hotel_engine"].dispose()


@pytest.fixture
def client(app):
    return app.test_client()


def csrf(client):
    with client.session_transaction() as session:
        return session["csrf_token"]


def login(client, email, password):
    client.get("/login")
    return client.post("/login", data={"csrf_token": csrf(client), "email": email, "password": password}, follow_redirects=True)


def test_home_and_rooms_load(client):
    assert client.get("/").status_code == 200
    assert b"Grand Horizon" in client.get("/").data
    assert b"Room 101" in client.get("/rooms").data


def test_public_cannot_access_reception(client):
    response = client.get("/reception")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_csrf_rejects_unprotected_post(client):
    assert client.post("/register", data={"name": "Bad"}).status_code == 400


def test_customer_cannot_access_admin(client):
    login(client, "guest@example.com", "customerpass123")
    assert client.get("/admin").status_code == 403
    assert client.get("/bookings").status_code == 200


def test_customer_can_book_and_cancel(client, app):
    login(client, "guest@example.com", "customerpass123")
    start = date.today() + timedelta(days=3)
    response = client.post("/bookings/new", data={
        "csrf_token": csrf(client), "room_id": "1", "guests": "1",
        "check_in": start.isoformat(), "check_out": (start + timedelta(days=2)).isoformat()
    }, follow_redirects=True)
    assert b"confirmed" in response.data
    with app.extensions["hotel_session_factory"]() as db:
        bid=db.scalar(select(Booking.id))
    assert bid
    response=client.post(f"/bookings/{bid}/cancel", data={"csrf_token": csrf(client)}, follow_redirects=True)
    assert b"cancelled" in response.data


def test_public_cannot_create_staff(client):
    client.get("/login")
    response=client.post("/admin/staff", data={"csrf_token": csrf(client), "name": "Fake"})
    assert response.status_code==302
    assert "/login" in response.headers["Location"]


def test_admin_can_create_receptionist(client):
    login(client,"admin@example.com","adminpassword123")
    response=client.post("/admin/staff", data={
        "csrf_token":csrf(client),"name":"New staff","email":"new@example.com","password":"newstaffpass123"
    }, follow_redirects=True)
    assert b"New staff" in response.data
    assert client.get("/admin/reports").status_code==200


def test_login_rejects_incorrect_password(client):
    response=login(client,"guest@example.com","incorrectpassword")
    assert b"Invalid credentials" in response.data


def test_logout_requires_csrf(client):
    login(client,"guest@example.com","customerpass123")
    assert client.post("/logout").status_code==400
    assert client.post("/logout",data={"csrf_token":csrf(client)}).status_code==302
    assert client.get("/bookings").status_code==302
