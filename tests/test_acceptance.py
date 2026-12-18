"""End-to-end checks for the CI runner's private, disposable MySQL schema."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
import os
from pathlib import Path
import secrets
import threading
import time

import pytest
from sqlalchemy import select, func
from sqlalchemy.engine import make_url
from werkzeug.security import generate_password_hash
from werkzeug.serving import make_server

from hotel.models import Base, Booking, Invoice, User, Room, Notification, AuditLog
from hotel.services import create_booking
from hotel.web import create_app
from hotel.notifications import deliver_pending


@pytest.fixture
def site():
    url = os.getenv("MYSQL_TEST_URL")
    if not url:
        pytest.skip("Requires a disposable hotel_test MySQL schema")
    cfg = make_url(url)
    assert cfg.host == "127.0.0.1" and cfg.database == "hotel_test"
    app = create_app(dict(TESTING=True, SECRET_KEY=secrets.token_hex(32), DATABASE_URL=url))
    password = secrets.token_urlsafe(16)
    factory = app.extensions["hotel_session_factory"]
    engine = app.extensions["hotel_engine"]
    with factory() as db:
        assert not db.scalar(select(func.count(User.id)))
        digest = generate_password_hash(password)
        for name, role in (("Alex", "admin"), ("Robin", "receptionist"),
                           ("Sam", "customer"), ("Toni", "customer")):
            db.add(User(name=name, email=f"{name.lower()}@example.test", role=role, password_hash=digest))
        db.add(Room(number="101", capacity=2, room_type="Standard", nightly_rate=Decimal("89.00")))
        db.commit()
    try:
        yield app, factory, password
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def post(c, path, **data):
    with c.session_transaction() as sess:
        data["csrf_token"] = sess["csrf_token"]
    return c.post(path, data=data, follow_redirects=True).get_data(as_text=True)


def login(app, name, password):
    c = app.test_client()
    c.get("/login")
    assert "Welcome back!" in post(c, "/login", email=name+"@example.test", password=password)
    return c


def stay():
    return dict(room_id="1", guests="1", check_in=date.today().isoformat(),
                check_out=(date.today()+timedelta(days=2)).isoformat())


def test_registration_and_ownership(site):
    app, factory, pwd = site
    c = app.test_client()
    c.get("/register")
    new = dict(name="Jess", email="jess@example.test", password=pwd)
    assert "Account created" in post(c, "/register", **new)
    assert "already registered" in post(c, "/register", **new)
    assert "valid name" in post(c, "/register", name="X", email="bad", password="short")
    owner = login(app, "jess", pwd)
    guest = login(app, "toni", pwd)
    assert "Booking #1 confirmed" in post(owner, "/bookings/new", **stay())
    assert "no reservations yet" in guest.get("/bookings").text
    assert "no messages" in guest.get("/notifications").text
    assert "not authorised" in post(guest, "/bookings/1/cancel")
    assert "booked for the selected dates" in post(guest, "/bookings/new", **stay())
    assert "No rooms matched" in guest.get("/rooms", query_string=stay()).text
    assert "Reservation cancelled" in post(owner, "/bookings/1/cancel")
    assert "Room 101" in guest.get("/rooms", query_string=stay()).text
    messages = owner.get("/notifications").text
    assert "Confirmation" in messages and "Cancellation" in messages
    print("CUSTOMER duplicate and invalid registration rejected, owner-only cancellation, history and re-search passed")


def test_reception_and_invoice(site):
    app, factory, pwd = site
    guest = login(app, "sam", pwd)
    staff = login(app, "robin", pwd)
    assert "Booking #1 confirmed" in post(guest, "/bookings/new", **stay())
    path = "/reception/bookings/1/"
    assert "Only checked-in" in post(staff, path+"check-out", extras="15")
    assert "Guest checked in" in post(staff, path+"check-in")
    assert "Only confirmed" in post(staff, path+"check-in")
    assert "Invalid additional" in post(staff, path+"check-out", extras="-1")
    invoice = post(staff, path+"check-out", extras="15")
    assert "£193.00" in invoice and "Print invoice" in invoice
    assert "Only checked-in" in post(staff, path+"check-out", extras="15")
    assert guest.get("/reception/invoices/1").status_code == 403
    with factory() as db:
        inv = db.scalars(select(Invoice)).one()
        assert (inv.room_charges, inv.extra_charges, inv.total) == (178, 15, 193)
        assert db.get(Booking, 1).status == "checked_out"
    print("STAFF 2 x 89 + 15 = 193 GBP, one invoice, repeated checkout rejected")


def test_admin_access_and_inventory(site):
    app, factory, pwd = site
    admin = login(app, "alex", pwd)
    assert "Room saved" in post(admin, "/admin/rooms/new", number="204", room_type="Deluxe",
                                capacity="2", nightly_rate="130")
    assert "Room saved" in post(admin, "/admin/rooms/2/edit", number="204", room_type="Deluxe",
                                capacity="3", nightly_rate="139", maintenance="on")
    assert "Room 204" not in admin.get("/rooms").text
    assert "Receptionist account created" in post(admin, "/admin/staff", name="Jo",
                                                 email="jo@example.test", password=pwd)
    desk = login(app, "jo", pwd)
    assert desk.get("/admin/reports").status_code == 403
    assert "Staff account updated" in post(admin, "/admin/staff/5/status", active="false")
    assert desk.get("/reception").status_code == 302
    desk.get("/login")
    assert "Invalid credentials" in post(desk, "/login", email="jo@example.test", password=pwd)
    assert "Staff account updated" in post(admin, "/admin/staff/5/status", active="true")
    assert login(app, "jo", pwd).get("/reception").status_code == 200
    assert "Total rooms</span><strong>2" in admin.get("/admin/reports").text
    with factory() as db:
        room = db.get(Room, 2)
        assert room.maintenance and room.capacity == 3 and room.nightly_rate == 139
    print("STAFF admin created and edited room, disabled and restored access, reports checked")


def test_smtp_loopback_and_retry(site, monkeypatch):
    from aiosmtpd.controller import Controller
    app, factory, pwd = site
    received = []

    class Sink:
        async def handle_DATA(self, server, session, envelope):
            received.append(envelope.rcpt_tos)
            return "250 Accepted"

    monkeypatch.setenv("SMTP_HOST", "127.0.0.1")
    monkeypatch.setenv("SMTP_PORT", "18025")
    monkeypatch.setenv("SMTP_TLS", "false")
    monkeypatch.delenv("SMTP_USERNAME", raising=False)
    with factory() as db:
        create_booking(db, 3, 1, date.today(), date.today()+timedelta(days=2), 1)
        assert deliver_pending(db, mode="smtp") == {"sent": 0, "failed": 1}
        assert db.get(Booking, 1).status == "confirmed" and db.get(Notification, 1).status == "failed"
        server = Controller(Sink(), hostname="127.0.0.1", port=18025)
        server.start()
        try:
            assert deliver_pending(db, mode="smtp") == {"sent": 1, "failed": 0}
            assert received == [["sam@example.test"]]
            assert db.get(Notification, 1).attempts == 2
            assert db.get(Notification, 1).status == "sent"
            print("SMTP LOOPBACK unavailable then successful retry, booking retained, one message captured")
        finally:
            server.stop()


def test_fifty_clients(site):
    """Two short, synchronised bursts. Each worker has its own Flask session."""
    app, factory, _ = site
    with factory() as db:
        users = [User(name=f"Guest {i}", role="customer", email=f"client{i}@example.test",
                      password_hash="unused") for i in range(50)]
        db.add_all(users)
        db.commit()
        ids = [u.id for u in users]

    start = threading.Barrier(50, timeout=45)
    def request_pair(uid):
        client = app.test_client()
        with client.session_transaction() as session:
            session["user_id"] = uid
            session["csrf_token"] = secrets.token_hex(16)
            token = session["csrf_token"]
        start.wait()
        begin = time.perf_counter()
        response = client.get("/rooms", query_string=stay())
        search = time.perf_counter() - begin
        assert response.status_code == 200 and "Room 101" in response.text
        start.wait()
        begin = time.perf_counter()
        response = client.post("/bookings/new", data=dict(stay(), csrf_token=token))
        elapsed = time.perf_counter() - begin
        assert response.status_code == 302
        with client.session_transaction() as session:
            message = session["_flashes"][-1][1]
        assert "confirmed" in message or "booked for the selected dates" in message
        return search, elapsed, "confirmed" in message

    with ThreadPoolExecutor(max_workers=50) as pool:
        observations = list(pool.map(request_pair, ids))
    p95 = [sorted(x[i] for x in observations)[47] for i in (0, 1)]
    accepted = sum(x[2] for x in observations)
    with factory() as db:
        counts = [db.scalar(select(func.count(model.id))) for model in (Booking, Notification, AuditLog)]
    print(f"LOAD 50 clients, nearest rank p95 search={p95[0]:.4f}s booking={p95[1]:.4f}s "
          f"accepted={accepted} rejected={50-accepted} booking/notification/audit={counts}")
    assert accepted == 1 and counts == [1, 1, 1]
    assert max(p95) <= 2


@pytest.mark.parametrize("browser_name", ["chrome", "msedge", "firefox"])
def test_live_staff_browser(site, browser_name):
    from playwright.sync_api import sync_playwright, expect
    import shutil
    app, factory, pwd = site
    if browser_name == "msedge" and not shutil.which("microsoft-edge"):
        pytest.skip("Edge is unavailable on this runner")
    server = make_server("127.0.0.1", 0, app, threaded=True)
    host = f"http://127.0.0.1:{server.server_port}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    output = Path("results")
    output.mkdir(exist_ok=True)
    try:
        with sync_playwright() as pw:
            if browser_name == "firefox":
                browser = pw.firefox.launch()
            else:
                browser = pw.chromium.launch(channel=browser_name)
            page = browser.new_page(viewport={"width": 1280, "height": 760})
            # Use synthetic guests and avoid third-party photo requests.
            page.route("https://**/*", lambda route: route.abort())
            def signin(who):
                page.context.clear_cookies()
                page.goto(host + "/login")
                page.fill('input[name="email"]', who + "@example.test")
                page.fill('input[name="password"]', pwd)
                page.get_by_role("button", name="Log in").click()
                expect(page.locator("main")).to_contain_text("Welcome back!")
            def capture(name, height):
                if browser_name == "chrome":
                    page.screenshot(path=str(output / (name+".png")),
                                    clip={"x": 0, "y": 0, "width": 1280, "height": height})
            def reserve():
                page.goto(host + "/rooms/1")
                values = stay()
                for key in ("check_in", "check_out"):
                    page.fill(f'input[name="{key}"]', values[key])
                page.get_by_role("button", name="Confirm reservation").click()
            signin("sam")
            reserve()
            expect(page.locator("main")).to_contain_text("Booking #1 confirmed")
            page.goto(host + "/notifications")
            expect(page.locator("tbody")).to_contain_text("Confirmation")
            capture("notifications", 465)
            signin("toni")
            reserve()
            expect(page.locator("main")).to_contain_text("Room is booked for the selected dates")
            capture("conflict", 395)
            signin("robin")
            page.get_by_role("button", name="Check in").click()
            expect(page.locator("main")).to_contain_text("Guest checked in")
            page.fill('input[name="extras"]', "15")
            capture("reception", 620)
            page.get_by_role("button", name="Check out / invoice").click()
            expect(page.locator(".invoice-paper")).to_contain_text("£193.00")
            if browser_name == "chrome":
                page.locator(".invoice-paper").screenshot(path=str(output / "invoice.png"))
            signin("alex")
            page.goto(host + "/admin/rooms/new")
            for k, value in dict(number="204", room_type="Deluxe", capacity="3", nightly_rate="139").items():
                page.fill(f'input[name="{k}"]', value)
            page.get_by_role("button", name="Save room").click()
            expect(page.locator("tbody")).to_contain_text("204")
            capture("rooms", 540)
            page.goto(host + "/admin/staff")
            page.get_by_role("button", name="Deactivate", exact=True).click()
            expect(page.locator("tbody")).to_contain_text("Inactive")
            capture("staff", 750)
            page.goto(host + "/admin/reports")
            expect(page.locator(".stats-grid")).to_contain_text("£193.00")
            capture("reports", 565)
            print(f"BROWSER {browser_name} {browser.version}: confirmation, overlap refusal, check-in/out, "
                  "invoice GBP 193, room 204, disabled receptionist and the revenue report verified")
            browser.close()
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


def test_local_https_cookie(site, tmp_path):
    """Check a trusted, ephemeral local endpoint. No production certificate is used."""
    import ssl
    import subprocess
    from urllib.request import urlopen
    app, _, _ = site
    key, cert = tmp_path / "key.pem", tmp_path / "cert.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                    "-keyout", str(key), "-out", str(cert), "-subj", "/CN=localhost",
                    "-addext", "subjectAltName=IP:127.0.0.1", "-days", "1"],
                   check=True, capture_output=True)
    app.config["SESSION_COOKIE_SECURE"] = True
    server = make_server("127.0.0.1", 0, app, ssl_context=(str(cert), str(key)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        trust = ssl.create_default_context(cafile=str(cert))
        with urlopen(f"https://127.0.0.1:{server.server_port}/login", context=trust, timeout=10) as resp:
            assert resp.status == 200
            cookie = resp.headers["Set-Cookie"]
            assert all(flag in cookie for flag in ["Secure", "HttpOnly", "SameSite=Lax"])
            print("HTTPS verified local certificate, secure cookie flags and login response")
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


def test_mysql_restore(site):
    """Round-trip one synthetic transaction through a dump on the temporary CI service."""
    import subprocess
    app, factory, _ = site
    container = os.getenv("MYSQL_SERVICE_ID")
    if not container:
        pytest.skip("Only run on the temporary CI database container")
    with factory() as db:
        create_booking(db, 3, 1, date.today(), date.today()+timedelta(days=2), 1)
    def execute(command, *args, data=None):
        return subprocess.run(["docker", "exec", "-i", container, command, "-uhotel_test",
                               "-pdisposable", *args, "hotel_test"], input=data,
                              check=True, capture_output=True).stdout
    dump = execute("mysqldump", "--no-tablespaces", "--single-transaction",
                   "--set-gtid-purged=OFF", "--skip-lock-tables")
    assert b"INSERT INTO `bookings`" in dump
    engine = app.extensions["hotel_engine"]
    Base.metadata.drop_all(engine)
    execute("mysql", data=dump)
    with factory() as db:
        booking = db.scalars(select(Booking)).one()
        assert booking.status == "confirmed"
        assert booking.customer.email == "sam@example.test" and booking.room.number == "101"
        assert db.scalars(select(Notification)).one().booking_id == booking.id
        assert db.scalars(select(AuditLog)).one().actor_id == booking.customer_id
        print("RESTORE verified booking, linked room, user, outbox and audit after MySQL dump and reload")
