import pytest
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session
from hotel.models import Base, Room, User
from hotel.storage import build_store


@pytest.fixture
def engine():
    eng, _ = build_store("sqlite://", create_schema=True)
    yield eng
    eng.dispose()


@pytest.fixture
def db(engine):
    with Session(engine, expire_on_commit=False) as session:
        yield session
        session.rollback()


@pytest.fixture
def actors(db):
    people = [
        User(name="Alice", email="alice@example.com", password_hash="not-a-real-hash", role="customer"),
        User(name="Bob", email="bob@example.com", password_hash="not-a-real-hash", role="customer"),
        User(name="Rachel", email="rachel@example.com", password_hash="not-a-real-hash", role="receptionist"),
        User(name="Admin", email="admin@example.com", password_hash="not-a-real-hash", role="admin"),
    ]
    db.add_all(people)
    db.commit()
    return people


@pytest.fixture
def rooms(db):
    r1=Room(number="101", room_type="Standard", capacity=2, nightly_rate=Decimal("80.00"), description="Test room")
    r2=Room(number="201", room_type="Suite", capacity=4, nightly_rate=Decimal("200.00"), description="Test suite")
    db.add_all([r1,r2]); db.commit()
    return r1,r2


@pytest.fixture
def dates():
    start = date.today() + timedelta(days=3)
    return start, start + timedelta(days=2)
