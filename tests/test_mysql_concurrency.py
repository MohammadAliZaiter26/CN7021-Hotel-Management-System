"""Optional end-to-end booking race test on a DEDICATED disposable MySQL test database.

Set MYSQL_TEST_URL to a DB whose name contains 'test'; this test drops its tables.
Example: MYSQL_TEST_URL=mysql+pymysql://hotel_user:pass@127.0.0.1/hotel_test
"""
import os
from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import pytest
from sqlalchemy import select
from hotel.models import Base, Booking, Room, User
from hotel.storage import build_store
from hotel.services import DomainError, create_booking


def test_two_simultaneous_requests_cannot_book_same_room():
    url = os.getenv("MYSQL_TEST_URL")
    if not url:
        pytest.skip("Set MYSQL_TEST_URL to run MySQL race test")
    if not url.startswith("mysql+") or "test" not in url.split("?",1)[0].rsplit("/",1)[-1].lower():
        pytest.fail("MYSQL_TEST_URL must point to a disposable MySQL database containing 'test' in its name")
    engine, Factory = build_store(url, create_schema=False)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    try:
        with Factory() as db:
            db.add_all([
                User(name="A", email="a@example.test", password_hash="dummy", role="customer"),
                User(name="B", email="b@example.test", password_hash="dummy", role="customer"),
                Room(number="101",room_type="Standard",capacity=2,nightly_rate=Decimal("100.00")),
            ])
            db.commit()
            users = [u.id for u in db.scalars(select(User).order_by(User.id)).all()]
            room_id = db.scalar(select(Room.id))
        start = date.today()+timedelta(days=7)
        def book_one(uid):
            with Factory() as db:
                try:
                    create_booking(db,uid,room_id,start,start+timedelta(days=2),1)
                    return "confirmed"
                except DomainError:
                    return "rejected"
        with ThreadPoolExecutor(max_workers=2) as executor:
            results=list(executor.map(book_one,users))
        assert sorted(results)==["confirmed","rejected"]
        with Factory() as db:
            assert len(db.scalars(select(Booking)).all())==1
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
