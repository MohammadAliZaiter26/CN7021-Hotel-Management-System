# Hotel Management System

A Flask and MySQL web application for room reservations, reception, billing and staff administration. SQLite supports local demonstrations and isolated tests.

## Verified build

[Python tests](https://github.com/MohammadAliZaiter26/CN7021-Hotel-Management-System/actions/runs/50413930018) and [Hotel acceptance](https://github.com/MohammadAliZaiter26/CN7021-Hotel-Management-System/actions/runs/50413930112) passed 41 automated cases at revision e3a8546 on 18 December 2026. The [test evidence](docs/TEST_RESULTS.md) explains how two customers could initially book the same room and how the corrected locking query prevented it.

## Project background

This application is an independently implemented successor to [contactvaibhavi/Online-Hotel-Management-System](https://github.com/contactvaibhavi/Online-Hotel-Management-System). Its Git history starts with the enhanced project import. The comparison test includes the [original booking function](tests/legacy/bookings.py) and [MIT licence](tests/legacy/LICENSE). It measures duplicate and adjacent stays in one booking path.

## What is implemented

| Area | Implemented functionality |
| --- | --- |
| Customer | Register, secure login/logout, room browsing/search by dates and capacity, booking, view/cancel own bookings, notification history |
| Receptionist | Role-restricted guest reservation list, date-controlled check-in/check-out, invoice generation and printing |
| Administrator | Staff creation, receptionist activation/deactivation, room creation/edit/maintenance status, booking statistics, occupancy and invoiced revenue |
| Reservation reliability | Server-side validation, overlap checks, InnoDB `SELECT ... FOR UPDATE` room locking and transactional booking insert |
| Email | Transactional outbox records for booking and cancellation; separate console demo or SMTP delivery command with retry attempts |
| Software engineering | Separation of routes/business logic/persistence, SQLAlchemy models, input validation, CSRF token checks, unit tests, web tests, GitHub Actions CI, UML models, documented risk register |

**Outside the current scope** — online payments, live external email worker by default, multi-property management, date-range analytics, staff password-reset workflow, 24/7 hosting, full database migration management, production backups or proven high-load scalability.

## Architecture

```
Browser (HTML + CSS + JS)
          |
Flask / hotel.web (sessions, roles, CSRF, route validation)
          |
Hotel service functions / hotel.services (business rules)
          |
SQLAlchemy ORM / hotel.models ──> MySQL 8 (InnoDB)
          |
Transactional outbox notifications
          |
manual/scheduled `python manage.py send-notifications` ──> Console demo or SMTP
```

### Quick start — Windows PowerShell with MySQL

Prerequisites: Python 3.11+, MySQL 8+, working MySQL login and a terminal in the project folder.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

1. In MySQL Workbench, execute `sql/create_database.sql` **after replacing its example password**. The SQL creates `hotel_management` and `hotel_user`. If your MySQL installation already has a suitable database user, adapt the SQL accordingly.
2. Edit `.env`: change `DATABASE_URL` to the matching MySQL username/password/host, set a strong random `SECRET_KEY`, then set `ADMIN_EMAIL` and a 12+ character `ADMIN_PASSWORD`.
3. Run:

```powershell
python manage.py init-db
python manage.py seed-rooms
python manage.py create-admin
python run.py
```

4. Visit **http://127.0.0.1:5000** in Chrome, Edge, Firefox or Safari. Create a customer account from the website; sign in with the administrator credentials from `.env` to manage rooms and create receptionists.
5. To process queued test email notifications:

```powershell
python manage.py send-notifications
```

With `NOTIFY_MODE=console`, this prints simulated emails, not actual emails. For real SMTP delivery set `NOTIFY_MODE=smtp` and configure `SMTP_*` in `.env`; invoke the command from a task scheduler/cron job for periodic sending. Do not put secrets in Git.

**PowerShell note:** If script execution is blocked, use `.\.venv\Scripts\python.exe` for all Python commands without activating the environment.

### Local SQLite demonstration

To explore the interface without a database server, set `DATABASE_URL=sqlite:///instance/hotel_dev.db` in `.env`, and run `init-db`, `seed-rooms`, `create-admin`, `run.py` as above. MySQL locking and concurrency behaviour must be verified against **MySQL** separately.

### Optional Docker Compose local MySQL demo

Set `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`, `SECRET_KEY`, `ADMIN_EMAIL` and `ADMIN_PASSWORD` in your local `.env` first; remove/ignore the `DATABASE_URL` from this file when using Compose (Compose supplies its internal URL). Then:

```sh
docker compose up --build -d
docker compose exec web python manage.py create-admin
```

Open `http://127.0.0.1:5000`. This Compose stack is for local course demonstrations; no TLS, external worker, load balancer, production backup or deployment hardening is configured.

## Main routes

| Route | Role | Purpose |
| --- | --- | --- |
| `/`, `/rooms`, `/rooms/<id>` | Public | Browse and search rooms |
| `/register`, `/login` | Public | Customer registration and authentication |
| `/bookings/new`, `/bookings`, `/bookings/<id>/cancel` | Customer | Book, view and cancel own reservations |
| `/notifications` | Customer | View own outbox events |
| `/reception` | Receptionist/Admin | View reservation operations |
| `/reception/bookings/<id>/check-in` | Receptionist/Admin | Check in |
| `/reception/bookings/<id>/check-out` | Receptionist/Admin | Check out; creates invoice |
| `/reception/invoices/<id>` | Receptionist/Admin | View/print invoice |
| `/admin` and `/admin/reports` | Admin | Statistics |
| `/admin/rooms`, `/admin/rooms/new`, `/admin/rooms/<id>/edit` | Admin | Inventory |
| `/admin/staff`, `/admin/staff/<id>/status` | Admin | Staff accounts and activation |

Every mutating route is HTTP POST and validates CSRF tokens; authentication and role checks are server-side. Password hashes use Werkzeug's password hashing. Real-world deployment must use HTTPS and independent security review.

## Running tests

```sh
python -m pytest -q tests/test_services.py
python -m pytest -q tests/test_web.py
python -m pytest -q --cov=hotel --cov-report=term-missing tests/test_services.py tests/test_web.py
```

The [acceptance workflow](.github/workflows/acceptance.yml) provisions a disposable MySQL 8.4 service and runs the remaining comparison, concurrency and browser tests. The database tests recreate tables in a local hotel_test schema. Use only an isolated test instance. The [results](docs/TEST_RESULTS.md) include the original failure and passing rerun.

## Coursework artefacts included

- `docs/CASE_STUDY.md`: hotel scenario, baseline issues, and enhancements.
- `docs/REQUIREMENTS_AND_TRACEABILITY.md`: functional, nonfunctional and acceptance criteria.
- `docs/ARCHITECTURE_AND_DESIGN.md`: components, transactions and data relationships.
- `docs/PROJECT_PLAN_AND_RISKS.md`: milestones, Git workflow and risk register.
- `docs/TEST_RESULTS.md`: measured results versus untested targets.
- `docs/GITHUB_COURSEWORK_INTEGRATION.md`: safe steps to fork and demonstrate real project enhancement.
- `docs/uml/conceptual/`: earlier proposed diagrams; conceptual UML class inheritance not implemented exactly.
- `docs/uml/implementation/`: updated UML diagrams matching the actual code, including editable `.puml` files and rendered PNG use-case/class views.
- `.github/workflows/tests.yml`: CI test workflow for GitHub.

## Constraints and security notes

- The initial demo uses an illustrative fictional hotel, not a real hotel database.
- MySQL row locking is part of the design; performance, security, and high-concurrency claims require your own measurement in the target environment.
- Room search reflects committed bookings at query time. If another user books a room before the current customer submits, the booking service re-checks under lock and rejects conflicts.
- The app uses `create_all` for a coursework starter, not migrations. Real production upgrades need Alembic and tested backups.
- `NOTIFY_MODE=console` marks demo notifications as sent locally; it does not send real emails.
- Customer passwords, names and emails in examples are **synthetic demo data**. Do not populate with real personal data without appropriate privacy controls.
- Room photographs load from external sites. Review the [photo sources](HOTEL_ROOM_PHOTO_SOURCES.md) and permissions before deployment.

## Source acknowledgement

The [upstream room booking handler](https://github.com/contactvaibhavi/Online-Hotel-Management-System/blob/cf414cb1b6df08338aa4ae1937e2eedc1252d8ce/app.py#L504-L598) is reproduced for comparison with its original licence. The test uses temporary MySQL tables and simulated form inputs.
