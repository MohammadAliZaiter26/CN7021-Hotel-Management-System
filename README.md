# Enhanced Online Hotel Management System (Web Application)

**MSc Advanced Software Engineering — demonstrable enhanced implementation**

Python / Flask backend • HTML, CSS and JavaScript frontend • MySQL 8 via SQLAlchemy/PyMySQL. **This is a browser-based web application, not a desktop executable.** A small SQLite option exists strictly for local demonstration and isolated tests.

## Original project and provenance (read before submitting)

The coursework starting point selected by the student is:

https://github.com/contactvaibhavi/Online-Hotel-Management-System

The published original project is an MIT-licensed Flask/MySQL application with room listings, booking, admin facilities and billing. **This package is an independently constructed, re-engineered successor informed by its functionality and source-code review; it is NOT a downloaded GitHub fork or a byte-for-byte modified copy of the original.** The environment could inspect the public repository but not clone its files. Consequently, no original source history or commits are represented as if they were included.

**To satisfy a lecturer who requires an enhanced version of an existing GitHub project**, fork and clone the original yourself, keep its original code, and add this working version in an `enhanced_web/` subdirectory on a development branch. Then make genuine, incremental commits and document the relationship between your original and enhanced architectures. The integration steps are in `docs/GITHUB_COURSEWORK_INTEGRATION.md`. Do not claim the ZIP itself is a fork or fabricated team commit evidence.

## What is implemented

| Area | Implemented functionality |
| --- | --- |
| Customer | Register, secure login/logout, room browsing/search by dates and capacity, booking, view/cancel own bookings, notification history |
| Receptionist | Role-restricted guest reservation list, date-controlled check-in/check-out, invoice generation and printing |
| Administrator | Staff creation, receptionist activation/deactivation, room creation/edit/maintenance status, booking statistics, occupancy and invoiced revenue |
| Reservation reliability | Server-side validation, overlap checks, InnoDB `SELECT ... FOR UPDATE` room locking and transactional booking insert |
| Email | Transactional outbox records for booking and cancellation; separate console demo or SMTP delivery command with retry attempts |
| Software engineering | Separation of routes/business logic/persistence, SQLAlchemy models, input validation, CSRF token checks, unit tests, web tests, GitHub Actions CI, UML models, documented risk register |

**Not implemented:** online payments, live external email worker by default, multi-property management, date-range analytics, staff password-reset workflow, 24/7 hosting, full database migration management, production backups or proven high-load scalability. Do not claim these are complete.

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

### Quick demo without MySQL (NOT for your MySQL acceptance proof)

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

The optional MySQL concurrency test uses a **disposable** database whose name contains `test` and drops/recreates its tables:

```sh
# In PowerShell (example only — use your actual dedicated test DB):
$env:MYSQL_TEST_URL='mysql+pymysql://hotel_user:password@127.0.0.1:3306/hotel_test'
python -m pytest -q tests/test_mysql_concurrency.py
```

See `docs/TEST_RESULTS.md`: 20 *core service* tests passed in the build environment. Flask was not installed in that isolated environment, so HTTP tests and live MySQL concurrency were authored but **not executed there**. Do not describe this as a fully runtime-verified MySQL deployment.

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
- The CSS room illustrations are simple CSS shapes; no copyrighted images or external CDNs are used.

## Source acknowledgement

Original inspiration / baseline: [contactvaibhavi/Online-Hotel-Management-System](https://github.com/contactvaibhavi/Online-Hotel-Management-System), MIT licence as shown on GitHub. This new source is separately authored and does not reproduce original files in the ZIP. Retain the original project's LICENSE and attribution in your actual fork.
