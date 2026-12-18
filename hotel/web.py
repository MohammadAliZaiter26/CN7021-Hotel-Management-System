"""Flask application factory, sessions, authorisation and template routes.

Run with: python run.py. Business rules are implemented in hotel.services.
"""
import hmac
import os
import re
import secrets
from datetime import date, timedelta
from decimal import Decimal
from functools import wraps
from pathlib import Path
from urllib.parse import urlsplit

from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from .models import Booking, Invoice, Notification, Room, User
from .storage import build_store
from .services import (DomainError, add_or_update_room, available_rooms, cancel_booking,
                       check_in_booking, check_out_booking, create_booking, create_staff,
                       dashboard_statistics, set_staff_active)

ROOT = Path(__file__).resolve().parent.parent
EMAIL_RE = re.compile(r"^[^\s@]{1,64}@[^\s@]{1,190}$")


def create_app(test_config=None):
    app = Flask(__name__, template_folder=str(ROOT / "templates"), static_folder=str(ROOT / "static"))
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "LOCAL_DEVELOPMENT_ONLY_CHANGE_ME"),
        DATABASE_URL=os.getenv("DATABASE_URL", "sqlite:///" + str(ROOT / "instance" / "hotel_dev.db")),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        TESTING=False,
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["TESTING"] and app.config["SECRET_KEY"] == "LOCAL_DEVELOPMENT_ONLY_CHANGE_ME":
        app.logger.warning("Set SECRET_KEY in .env before deploying; default is for local demo only.")
    if app.config["DATABASE_URL"].startswith("sqlite:///"):
        (ROOT / "instance").mkdir(parents=True, exist_ok=True)
    engine, SessionLocal = build_store(app.config["DATABASE_URL"], create_schema=True)
    app.extensions["hotel_engine"] = engine
    app.extensions["hotel_session_factory"] = SessionLocal

    @app.before_request
    def load_user():
        g.db = SessionLocal()
        g.user = None
        uid = session.get("user_id")
        if uid is not None:
            user = g.db.get(User, uid)
            if user and user.active:
                g.user = user
            else:
                session.clear()
        # CSRF protects all state-changing requests, including login and logout.
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            sent = request.form.get("csrf_token", "") or request.headers.get("X-CSRF-Token", "")
            expected = session.get("csrf_token", "")
            if not sent or not expected or not hmac.compare_digest(sent, expected):
                abort(400, description="CSRF validation failed. Refresh the page and retry.")

    @app.teardown_request
    def end_db(exc):
        db = g.pop("db", None)
        if db is not None:
            db.rollback()  # any uncommitted read/transaction; writes commit explicitly in services
            db.close()

    @app.context_processor
    def common():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return {"current_user": g.get("user"), "csrf_token": session["csrf_token"], "today": date.today(), "room_photos": ['https://turkiyeturizmansiklopedisi.com/uploads/img/2025/04/11/3c29175f79273325e2dbcb493b3662b8f2e6bfc1_th.png', 'https://grpstat.com/DealImages/G-sej2pjyn/01979_766-511.jpg', 'https://roomwell.co.uk/cdn/shop/articles/blog-standards-of-5-star-hotel-rooms.jpg?v=1784531558&width=900', 'https://offy.co/wp-content/uploads/2025/03/315733092.jpg', 'https://www.hotel-oldcontinent.com/app/uploads/2025/04/dsc_0420-2048x1363.jpg']}

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' https: data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
        return response

    def require(*roles):
        def decorate(fn):
            @wraps(fn)
            def inner(*args, **kwargs):
                if g.user is None:
                    flash("Please log in to continue.", "warning")
                    return redirect(url_for("login"))
                if roles and g.user.role not in roles:
                    abort(403)
                return fn(*args, **kwargs)
            return inner
        return decorate

    def try_date(value):
        try:
            return date.fromisoformat(value)
        except (ValueError, TypeError):
            raise DomainError("Enter valid ISO dates (YYYY-MM-DD).")

    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(400)
    def error_page(error):
        return render_template("error.html", message=error.description, status=error.code), error.code

    @app.get("/")
    def home():
        rooms = g.db.scalars(select(Room).where(Room.maintenance.is_(False)).order_by(Room.number).limit(6)).all()
        return render_template("home.html", rooms=rooms)

    @app.get("/rooms")
    def rooms():
        start_str = request.args.get("check_in", "")
        end_str = request.args.get("check_out", "")
        try:
            guests = int(request.args.get("guests") or 1)
            start = try_date(start_str) if start_str else None
            end = try_date(end_str) if end_str else None
            result = available_rooms(g.db, start, end, guests)
        except (DomainError, ValueError) as exc:
            flash(str(exc), "danger")
            result = []
        return render_template("rooms.html", rooms=result, check_in=start_str, check_out=end_str, guests=request.args.get("guests", "1"))

    @app.get("/rooms/<int:room_id>")
    def room_details(room_id):
        room = g.db.get(Room, room_id)
        if not room or room.maintenance:
            abort(404)
        return render_template("room.html", room=room)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            if not 1 <= len(name) <= 100 or not EMAIL_RE.fullmatch(email) or len(password) < 12:
                flash("Provide a valid name, email and password (at least 12 characters).", "danger")
            else:
                try:
                    g.db.add(User(name=name, email=email, password_hash=generate_password_hash(password), role="customer"))
                    g.db.commit()
                    flash("Account created. Please log in.", "success")
                    return redirect(url_for("login"))
                except IntegrityError:
                    g.db.rollback()
                    flash("This email is already registered.", "danger")
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = g.db.scalar(select(User).where(User.email == email))
            if user and user.active and check_password_hash(user.password_hash, password):
                session.clear()
                session["user_id"] = user.id
                session["csrf_token"] = secrets.token_urlsafe(32)
                session.permanent = True
                flash("Welcome back!", "success")
                return redirect(url_for("admin_home" if user.role == "admin" else "reception_home" if user.role == "receptionist" else "my_bookings"))
            flash("Invalid credentials.", "danger")
        return render_template("login.html")

    @app.post("/logout")
    @require()
    def logout():
        session.clear()
        flash("You have logged out.", "success")
        return redirect(url_for("home"))

    @app.post("/bookings/new")
    @require("customer")
    def new_booking():
        try:
            booking = create_booking(g.db, g.user.id, int(request.form["room_id"]),
                                     try_date(request.form.get("check_in")), try_date(request.form.get("check_out")),
                                     int(request.form.get("guests", "1")))
            flash(f"Booking #{booking.id} confirmed. Confirmation is queued.", "success")
            return redirect(url_for("my_bookings"))
        except (DomainError, ValueError, KeyError) as exc:
            flash(str(exc), "danger")
            return redirect(url_for("rooms"))

    @app.get("/bookings")
    @require("customer")
    def my_bookings():
        bookings = g.db.scalars(select(Booking).where(Booking.customer_id == g.user.id).order_by(Booking.created_at.desc())).all()
        return render_template("bookings.html", bookings=bookings)

    @app.post("/bookings/<int:booking_id>/cancel")
    @require("customer")
    def cancel(booking_id):
        try:
            cancel_booking(g.db, booking_id, g.user)
            flash("Reservation cancelled. Notification queued.", "success")
        except DomainError as exc:
            flash(str(exc), "danger")
        return redirect(url_for("my_bookings"))

    @app.get("/notifications")
    @require("customer")
    def notifications():
        rows = g.db.scalars(select(Notification).where(Notification.user_id == g.user.id).order_by(Notification.created_at.desc())).all()
        return render_template("notifications.html", notifications=rows)

    @app.get("/reception")
    @require("receptionist", "admin")
    def reception_home():
        rows = g.db.scalars(select(Booking).order_by(Booking.check_in.desc()).limit(100)).all()
        return render_template("reception.html", bookings=rows)

    @app.post("/reception/bookings/<int:booking_id>/check-in")
    @require("receptionist", "admin")
    def check_in(booking_id):
        try:
            check_in_booking(g.db, booking_id, g.user)
            flash("Guest checked in.", "success")
        except DomainError as exc:
            flash(str(exc), "danger")
        return redirect(url_for("reception_home"))

    @app.post("/reception/bookings/<int:booking_id>/check-out")
    @require("receptionist", "admin")
    def check_out(booking_id):
        try:
            invoice = check_out_booking(g.db, booking_id, g.user, request.form.get("extras", "0"))
            flash("Checkout completed and invoice created.", "success")
            return redirect(url_for("show_invoice", invoice_id=invoice.id))
        except DomainError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("reception_home"))

    @app.get("/reception/invoices/<int:invoice_id>")
    @require("receptionist", "admin")
    def show_invoice(invoice_id):
        invoice = g.db.get(Invoice, invoice_id)
        if not invoice:
            abort(404)
        return render_template("invoice.html", invoice=invoice)

    @app.get("/admin")
    @require("admin")
    def admin_home():
        return render_template("admin.html", statistics=dashboard_statistics(g.db))

    @app.get("/admin/rooms")
    @require("admin")
    def admin_rooms():
        return render_template("admin_rooms.html", rooms=g.db.scalars(select(Room).order_by(Room.number)).all())

    @app.route("/admin/rooms/new", methods=["GET", "POST"])
    @require("admin")
    def admin_new_room():
        if request.method == "POST":
            return save_room(None)
        return render_template("room_form.html", room=None)

    @app.route("/admin/rooms/<int:room_id>/edit", methods=["GET", "POST"])
    @require("admin")
    def admin_edit_room(room_id):
        room = g.db.get(Room, room_id)
        if not room:
            abort(404)
        if request.method == "POST":
            return save_room(room)
        return render_template("room_form.html", room=room)

    def save_room(room):
        try:
            add_or_update_room(g.db, g.user, room=room, number=request.form.get("number", ""),
                               room_type=request.form.get("room_type", ""), capacity=int(request.form.get("capacity", "0")),
                               nightly_rate=request.form.get("nightly_rate", ""), description=request.form.get("description", ""),
                               maintenance=request.form.get("maintenance") == "on")
            flash("Room saved successfully.", "success")
            return redirect(url_for("admin_rooms"))
        except (DomainError, ValueError) as exc:
            flash(str(exc), "danger")
            return render_template("room_form.html", room=room), 400

    @app.route("/admin/staff", methods=["GET", "POST"])
    @require("admin")
    def admin_staff():
        if request.method == "POST":
            try:
                password = request.form.get("password", "")
                if len(password) < 12:
                    raise DomainError("Staff password must be at least 12 characters.")
                create_staff(g.db, g.user, name=request.form.get("name", ""),
                             email=request.form.get("email", ""), password_hash=generate_password_hash(password))
                flash("Receptionist account created.", "success")
                return redirect(url_for("admin_staff"))
            except DomainError as exc:
                flash(str(exc), "danger")
        users = g.db.scalars(select(User).where(User.role.in_(("admin", "receptionist"))).order_by(User.name)).all()
        return render_template("staff.html", users=users)

    @app.post("/admin/staff/<int:staff_id>/status")
    @require("admin")
    def admin_staff_status(staff_id):
        try:
            desired = request.form.get("active") == "true"
            set_staff_active(g.db, g.user, staff_id, desired)
            flash("Staff account updated.", "success")
        except DomainError as exc:
            flash(str(exc), "danger")
        return redirect(url_for("admin_staff"))

    @app.get("/admin/reports")
    @require("admin")
    def admin_reports():
        return render_template("reports.html", statistics=dashboard_statistics(g.db))

    return app
