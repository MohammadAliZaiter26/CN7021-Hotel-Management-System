"""Business rules separated from HTTP/UI; independent unit tests run on SQLite."""
from datetime import date
from decimal import Decimal, InvalidOperation
from sqlalchemy import select, func, text
from sqlalchemy.exc import IntegrityError
from .models import AuditLog, Booking, Invoice, Notification, Room, User


class DomainError(ValueError):
    """Expected, user-facing validation/business-rule exception."""


def log_event(db, actor_id, action, details):
    db.add(AuditLog(actor_id=actor_id, action=action, details=details[:250]))


def validate_dates(check_in, check_out, *, allow_past=False):
    if not isinstance(check_in, date) or not isinstance(check_out, date):
        raise DomainError("Enter valid check-in and check-out dates.")
    if not allow_past and check_in < date.today():
        raise DomainError("Check-in cannot be in the past.")
    if check_out <= check_in:
        raise DomainError("Check-out must be after check-in.")
    if (check_out - check_in).days > 90:
        raise DomainError("A stay may not exceed 90 nights.")


def has_overlap(db, room_id, start, end, *, lock=False):
    stmt = select(Booking.id).where(
        Booking.room_id == room_id,
        Booking.status.in_(("confirmed", "checked_in")),
        Booking.check_in < end,
        Booking.check_out > start,
    ).limit(1)
    # A prior customer lookup may have established a REPEATABLE READ snapshot.
    # Once the room lock is held, use a current read to see the last writer.
    if lock:
        stmt = stmt.with_for_update()
    return db.scalar(stmt) is not None


def available_rooms(db, start=None, end=None, guests=1):
    if guests < 1:
        raise DomainError("At least one guest is required.")
    if (start is None) != (end is None):
        raise DomainError("Both dates are required to search availability.")
    if start is not None:
        validate_dates(start, end)
    rooms = db.scalars(select(Room).where(Room.maintenance.is_(False), Room.capacity >= guests).order_by(Room.number)).all()
    if start is None:
        return rooms
    return [room for room in rooms if not has_overlap(db, room.id, start, end)]


def create_booking(db, customer_id, room_id, start, end, guests):
    """Atomic booking: lock Room row with FOR UPDATE (MySQL/InnoDB), then check overlap.

    For SQLite demo we issue BEGIN IMMEDIATE so a writer serialises the check+insert.
    This has different locking semantics from MySQL; concurrency acceptance must use MySQL.
    """
    try:
        validate_dates(start, end)
        if guests < 1:
            raise DomainError("At least one guest is required.")
        if db.bind.dialect.name == "sqlite" and not db.in_transaction():
            db.execute(text("BEGIN IMMEDIATE"))
        user = db.get(User, customer_id)
        if user is None or user.role != "customer" or not user.active:
            raise DomainError("Only active customers can book a room.")
        room = db.scalar(select(Room).where(Room.id == room_id).with_for_update())
        if not room or room.maintenance:
            raise DomainError("This room is unavailable.")
        if guests > room.capacity:
            raise DomainError("The room cannot accommodate that many guests.")
        if has_overlap(db, room_id, start, end, lock=True):
            raise DomainError("Room is booked for the selected dates. Choose another room or dates.")
        booking = Booking(customer_id=customer_id, room_id=room_id, check_in=start, check_out=end,
                          guests=guests, nightly_rate=room.nightly_rate, status="confirmed")
        db.add(booking)
        db.flush()
        db.add(Notification(user_id=customer_id, booking_id=booking.id, event="confirmation"))
        log_event(db, customer_id, "booking.created", f"Booking {booking.id} for room {room.number}")
        db.commit()
        return booking
    except Exception:
        db.rollback()
        raise


def cancel_booking(db, booking_id, actor):
    try:
        booking = db.scalar(select(Booking).where(Booking.id == booking_id).with_for_update())
        if not booking:
            raise DomainError("Booking not found.")
        if actor.role != "admin" and booking.customer_id != actor.id:
            raise DomainError("You are not authorised to cancel this booking.")
        if actor.role not in ("customer", "admin"):
            raise DomainError("You are not authorised to cancel this booking.")
        if booking.status != "confirmed":
            raise DomainError("Only confirmed reservations can be cancelled.")
        if booking.check_in < date.today():
            raise DomainError("Past reservations cannot be cancelled.")
        booking.status = "cancelled"
        db.add(Notification(user_id=booking.customer_id, booking_id=booking.id, event="cancellation"))
        log_event(db, actor.id, "booking.cancelled", f"Booking {booking.id}")
        db.commit()
        return booking
    except Exception:
        db.rollback()
        raise


def check_in_booking(db, booking_id, actor):
    try:
        if actor.role not in ("receptionist", "admin"):
            raise DomainError("Staff permission required.")
        booking = db.scalar(select(Booking).where(Booking.id == booking_id).with_for_update())
        if not booking or booking.status != "confirmed":
            raise DomainError("Only confirmed reservations can be checked in.")
        if not (booking.check_in <= date.today() < booking.check_out):
            raise DomainError("The booking is not within its check-in window.")
        booking.status = "checked_in"
        log_event(db, actor.id, "booking.check_in", f"Booking {booking.id}")
        db.commit()
        return booking
    except Exception:
        db.rollback()
        raise


def check_out_booking(db, booking_id, actor, extras=Decimal("0.00")):
    try:
        if actor.role not in ("receptionist", "admin"):
            raise DomainError("Staff permission required.")
        booking = db.scalar(select(Booking).where(Booking.id == booking_id).with_for_update())
        if not booking or booking.status != "checked_in":
            raise DomainError("Only checked-in guests can check out.")
        if booking.invoice:
            raise DomainError("Invoice already exists.")
        try:
            extras = Decimal(str(extras)).quantize(Decimal("0.01"))
        except InvalidOperation:
            raise DomainError("Invalid additional charges.")
        if not extras.is_finite() or extras < 0 or extras > Decimal("999999.00"):
            raise DomainError("Invalid additional charges.")
        nights = (booking.check_out - booking.check_in).days
        base = (booking.nightly_rate * nights).quantize(Decimal("0.01"))
        invoice = Invoice(booking_id=booking.id, room_charges=base, extra_charges=extras, total=base + extras)
        booking.status = "checked_out"
        db.add(invoice)
        log_event(db, actor.id, "booking.check_out", f"Booking {booking.id}, invoice issued")
        db.commit()
        return invoice
    except Exception:
        db.rollback()
        raise


def add_or_update_room(db, actor, *, number, room_type, capacity, nightly_rate, description="", room=None, maintenance=False):
    try:
        if actor.role != "admin":
            raise DomainError("Administrator permission required.")
        number = number.strip()
        room_type = room_type.strip()
        if not 1 <= len(number) <= 15 or not 1 <= len(room_type) <= 40:
            raise DomainError("Enter a valid room number and type.")
        if not isinstance(capacity, int) or not 1 <= capacity <= 20:
            raise DomainError("Room capacity must be between 1 and 20.")
        try:
            nightly_rate = Decimal(str(nightly_rate)).quantize(Decimal("0.01"))
        except InvalidOperation:
            raise DomainError("Invalid nightly rate.")
        if not nightly_rate.is_finite() or nightly_rate < 0 or nightly_rate > Decimal("999999.00"):
            raise DomainError("Invalid nightly rate.")
        # Do not mark a room for maintenance while future/live reservations exist.
        if room and maintenance:
            conflict = db.scalar(select(Booking.id).where(
                Booking.room_id == room.id,
                Booking.status.in_(("confirmed", "checked_in")),
                Booking.check_out > date.today()
            ).limit(1))
            if conflict is not None:
                raise DomainError("Cannot mark this room for maintenance while active/future reservations exist.")
        target = room if room else Room()
        target.number, target.room_type, target.capacity = number, room_type, capacity
        target.nightly_rate, target.description, target.maintenance = nightly_rate, description[:1000], bool(maintenance)
        db.add(target)
        db.flush()
        log_event(db, actor.id, "room.updated" if room else "room.created", f"Room {target.number}")
        db.commit()
        return target
    except IntegrityError:
        db.rollback()
        raise DomainError("Room number already exists.")
    except Exception:
        db.rollback()
        raise


def create_staff(db, actor, *, name, email, password_hash):
    if actor.role != "admin":
        raise DomainError("Administrator permission required.")
    email = email.strip().lower()
    if not name.strip() or "@" not in email:
        raise DomainError("Enter a valid staff name and email.")
    user = User(name=name.strip()[:100], email=email, password_hash=password_hash, role="receptionist")
    try:
        db.add(user)
        db.flush()
        log_event(db, actor.id, "staff.created", f"Receptionist {user.id}")
        db.commit()
        return user
    except IntegrityError:
        db.rollback()
        raise DomainError("Email address already registered.")


def set_staff_active(db, actor, staff_id, active):
    """Allow administrators to activate/deactivate receptionist accounts only."""
    try:
        if actor.role != "admin":
            raise DomainError("Administrator permission required.")
        staff = db.get(User, staff_id)
        if not staff or staff.role != "receptionist":
            raise DomainError("Only receptionist accounts can be updated here.")
        staff.active = bool(active)
        log_event(db, actor.id, "staff.activated" if active else "staff.deactivated", f"Receptionist {staff.id}")
        db.commit()
        return staff
    except Exception:
        db.rollback()
        raise


def dashboard_statistics(db):
    total_rooms = db.scalar(select(func.count(Room.id))) or 0
    active = db.scalar(select(func.count(Booking.id)).where(Booking.status.in_(("confirmed", "checked_in")))) or 0
    completed = db.scalar(select(func.count(Booking.id)).where(Booking.status == "checked_out")) or 0
    revenue = db.scalar(select(func.sum(Invoice.total))) or Decimal("0.00")
    today = date.today()
    usable_rooms = db.scalar(select(func.count(Room.id)).where(Room.maintenance.is_(False))) or 0
    occupied = db.scalar(select(func.count(func.distinct(Booking.room_id))).where(
        Booking.status.in_(("confirmed", "checked_in")),
        Booking.check_in <= today, Booking.check_out > today,
        Booking.room_id.in_(select(Room.id).where(Room.maintenance.is_(False)))
    )) or 0
    occupancy = round(100 * occupied / usable_rooms, 1) if usable_rooms else 0.0
    return {"rooms": total_rooms, "active_bookings": active, "completed_stays": completed,
            "invoiced_revenue": revenue, "occupied_today": occupied, "occupancy_pct": occupancy}
