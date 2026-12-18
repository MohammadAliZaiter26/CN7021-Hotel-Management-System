# Architecture and Design — Implementation

## Technology

Python 3.11+, Flask, SQLAlchemy ORM, PyMySQL connector for MySQL 8/InnoDB, Jinja2 HTML templates, hand-written responsive CSS, vanilla JavaScript and pytest. No Electron, Tkinter, PyQt or desktop-only software.

## Modules and responsibilities

- `hotel/models.py`: SQLAlchemy entities (`User`, `Room`, `Booking`, `Invoice`, `Notification`, `AuditLog`). All bookings reference customer and room IDs. Account roles are values in `User.role` rather than separate Python subclasses.
- `hotel/services.py`: business rules for booking, cancellation, check-in/out, pricing, room inventory, staff activation and reports. Raises `DomainError` for invalid use cases and explicitly commits or rolls back writes.
- `hotel/web.py`: Flask application factory, session authentication, CSRF checks, role restrictions and HTML routing. Routes delegate core decisions to services.
- `hotel/storage.py`: DB engine creation and per-request SQLAlchemy sessions.
- `hotel/notifications.py`: pending-event processing, retry counters and console/SMTP output. Notification records are created in the same transaction as booking/cancellation. Delivery occurs later.
- `run.py`, `manage.py`: development server and administrator commands.
- `templates/`, `static/`: browser presentation.

## Database relationships

- `User (1)` → `Booking (0..*)`: one customer can make many bookings, each booking has one customer.
- `Room (1)` → `Booking (0..*)`: a room has multiple bookings over time, no overlapping active stays.
- `Booking (1)` → `Invoice (0..1)`: checkout creates at most one invoice.
- `Booking (1)` → `Notification (0..*)`: confirmation/cancellation events.
- `User (0..1)` → `AuditLog (0..*)`: possible logged actor.

## Transaction-safe reservation algorithm

```text
validate dates and guest count
BEGIN transaction
SELECT room FROM rooms WHERE id=? FOR UPDATE  -- MySQL/InnoDB
reject if room unavailable / insufficient capacity
SELECT id FROM bookings WHERE room_id=? AND status IN ('confirmed','checked_in')
  AND check_in < new_checkout AND check_out > new_checkin
reject and ROLLBACK if overlap exists
INSERT booking (AUTO_INCREMENT id, status='confirmed')
INSERT confirmation notification in outbox
INSERT audit event
COMMIT
```

Exclusive checkout semantics allow a new booking on the previous guest's checkout date. The MySQL row lock serialises concurrent reservations of the same room, so the second transaction sees the first committed booking. SQLite demo uses `BEGIN IMMEDIATE` but is not a substitute for MySQL race testing.

## Authentication and authorisation

Customer registration assigns the role `customer` server-side. Admin accounts are provisioned only through a local CLI command; only administrators can create or deactivate receptionists. Each protected route reloads the user from the database and checks `active`, so deactivation takes effect on the next request. Password hashes are produced with Werkzeug. Session cookies are HttpOnly and SameSite=Lax; production should set `COOKIE_SECURE=true` behind TLS. All POSTs require a random session CSRF token; mutating operations never use GET.

## Booking state machine

```text
CONFIRMED --[eligible customer cancellation]--> CANCELLED
     |
     +--[within stay window; receptionist/admin]--> CHECKED_IN
                                                 |
                                                 +--[checkout; invoice]--> CHECKED_OUT
```

No reverse transitions. Checkout creates the invoice atomically with the status change. Currently staff may complete checkout before the planned departure date and the invoice uses reserved nights. This is a documented simplification, not a full real-world billing policy.

## Reporting

Room inventory size, active booking count, completed stays, invoiced totals, and **today's** occupied room percentage are calculated in SQLAlchemy queries. Invoiced revenue is not verified payment revenue. This prototype does not calculate forecasting, date-filtered revenue or historical occupancy percentages.

## Notification architecture

The transactional outbox avoids losing a booking if SMTP is down; it does not guarantee exactly-once email delivery (a dispatcher crash after SMTP send but before marking sent can cause a duplicate). Demo mode prints notifications and marks them sent. A real deployment needs an automatically scheduled worker and appropriate delivery monitoring.

## Earlier proposed UML versus implemented UML

The `docs/uml/conceptual/` diagrams are early designs and show `Customer`/`Staff` as subclasses of `User` and separate service classes. The implementation uses one SQLAlchemy `User` entity differentiated by its `role` field, and business functions in `hotel.services`. The **as-built** diagrams under `docs/uml/implementation/` are the accurate representation of this code; use them in an implementation-focused presentation. Do not state that conceptual inheritance is already coded.

## Known omissions and improvement backlog

MySQL load tests, security penetration testing, Alembic migrations, actual payment service, automatic outbox task scheduling, staff password reset, rate-limited login, reservation modifications, refunds, taxes, itemised categories for extras, fully audited access to guest records, and formal recoverability testing are future work. User security, data-retention and regulatory compliance require further professional review before any real use.
