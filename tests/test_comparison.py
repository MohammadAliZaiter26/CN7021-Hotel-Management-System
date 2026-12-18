"""Replay the same three room requests on both booking paths in CI's MySQL service."""
from datetime import date, timedelta
from itertools import count
from pathlib import Path
from types import SimpleNamespace
import os
import runpy

import pytest
import pymysql
from sqlalchemy import select
from sqlalchemy.engine import make_url

from hotel.models import Base, Booking, Room, User
from hotel.services import DomainError, create_booking
from hotel.storage import build_store


def test_original_and_enhanced_room_requests():
    url = os.environ.get("MYSQL_TEST_URL")
    if not url:
        pytest.skip("Requires CI's disposable hotel_test schema")
    config = make_url(url)
    assert config.host == "127.0.0.1" and config.database == "hotel_test"
    start = date.today() + timedelta(days=7)
    stays = [(start, start + timedelta(days=2)), (start, start + timedelta(days=2)),
             (start + timedelta(days=2), start + timedelta(days=4))]
    # TEMPORARY tables model only the upstream columns used by the handler.
    # No additional database triggers or deployment-specific constraints are assumed.
    with pymysql.connect(host=config.host, user=config.username, password=config.password,
                         database=config.database, port=config.port or 3306,
                         cursorclass=pymysql.cursors.DictCursor) as con:
        with con.cursor() as cur:
            cur.execute("CREATE TEMPORARY TABLE rooms(r_id VARCHAR(10) PRIMARY KEY, r_type VARCHAR(20), r_status INT)")
            cur.execute("CREATE TEMPORARY TABLE charges(code INT, type VARCHAR(20), cost DECIMAL(10,2))")
            cur.execute("CREATE TEMPORARY TABLE bookings(b_id INT PRIMARY KEY, r_id VARCHAR(10), g_id INT, b_status INT, a_id VARCHAR(10), st DATE, et DATE, f_type VARCHAR(20), f_cost DECIMAL(10,2))")
            cur.execute("CREATE TEMPORARY TABLE guests(g_id INT PRIMARY KEY, g_name TEXT, g_email TEXT, g_count INT, g_streetno TEXT, g_city TEXT, g_state TEXT, g_country TEXT, g_pincode TEXT)")
            cur.execute("INSERT INTO rooms VALUES ('R101','Standard',0)")
            cur.execute("INSERT INTO charges VALUES (1,'Standard',89)")
        seq = count(1)
        form = SimpleNamespace()
        fixture = Path(__file__).parent / "legacy" / "bookings.py"
        legacy = runpy.run_path(str(fixture), init_globals={
            "mysql": SimpleNamespace(connection=con), "BookingForm": lambda: form,
            "random": SimpleNamespace(randint=lambda lo, hi: lo + next(seq)),
            "request": SimpleNamespace(method="POST"), "flash": lambda *args: None,
            "redirect": lambda url: url, "url_for": lambda endpoint, **kw: endpoint,
        })
        baseline = []
        for idx, (arrival, departure) in enumerate(stays):
            values = dict(check_in=arrival, check_out=departure, count="1", name="Guest",
                          email=f"guest{idx}@example.test", streetno="Unit 1", city="London",
                          state="London", country="UK", pincode="000000")
            for key, value in values.items():
                setattr(form, key, SimpleNamespace(data=value))
            legacy["bookings"]("R101")
            with con.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS n FROM bookings WHERE r_id='R101'")
                baseline.append(cur.fetchone()["n"])
    engine, factory = build_store(url, create_schema=False)
    Base.metadata.create_all(engine)
    try:
        with factory() as db:
            guests = [User(name="Guest", email=f"guest{i}@example.test", role="customer",
                           password_hash="unused") for i in range(3)]
            room = Room(number="101", room_type="Standard", capacity=2, nightly_rate=89)
            db.add_all([room, *guests])
            db.commit()
            current = []
            for guest, (arrival, departure) in zip(guests, stays):
                try:
                    create_booking(db, guest.id, room.id, arrival, departure, 1)
                except DomainError as exc:
                    assert "booked for the selected dates" in str(exc)
                current.append(len(db.scalars(select(Booking.id)).all()))
            print(f"COMPARISON new / duplicate / adjacent, cumulative rows: upstream={baseline}, enhanced={current}")
            assert baseline == [1, 2, 3]
            assert current == [1, 1, 2]
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
