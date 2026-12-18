# Test evidence — build environment, 23 November 2026

## Executed checks

```text
$ python -m pytest -q --cov=hotel.services --cov=hotel.models --cov-report=term tests/test_services.py
....................                                                     [100%]
20 passed in 0.63s

Name                Stmts   Miss  Cover
---------------------------------------
hotel/models.py        72      0   100%
hotel/services.py     195     28    86%
---------------------------------------
TOTAL                 267     28    90%
```

Additionally, `python -m compileall -q` completed and all 16 Jinja2 HTML templates were parsed without syntax errors.

**This 90% result applies only to `hotel.models` + `hotel.services`. It is NOT overall web-application coverage and is NOT a measured live MySQL concurrency result.**

## Checks authored but not executed in this environment

- `tests/test_web.py`: Flask route integration, CSRF, RBAC and customer booking scenarios. Flask/Werkzeug dependencies were unavailable in this environment and installing dependencies over the network failed; run with a normal Python installation after `pip install -r requirements.txt`.
- `tests/test_mysql_concurrency.py`: two simultaneous bookings on a dedicated disposable MySQL database. Requires accessible MySQL 8 configured via `MYSQL_TEST_URL`.
- Real SMTP delivery: requires configured SMTP server; console mode only simulates delivery.
- Browser compatibility, response-time load tests, security audit and production recovery.

## Manual UAT checklist

- [ ] Create a customer account and log in.
- [ ] Search room 101 for future dates; confirm it appears before booking.
- [ ] Book it once; confirm booking ID, notification record and room availability change.
- [ ] Attempt the same dates from a second customer; confirm rejection.
- [ ] Cancel the first booking; confirm the same dates become available again.
- [ ] Create a receptionist from the admin dashboard; log in as the receptionist.
- [ ] Check in a booking on the correct arrival date, check out, print an invoice.
- [ ] Try to access `/admin` as customer and confirm denial.
- [ ] Deactivate receptionist account; confirm next request loses staff access.
- [ ] Run `send-notifications`, verify console demo or SMTP result.
- [ ] Run the MySQL parallel booking race test and record results.

## Evidence improvements still needed

Use a baseline checkout of the original GitHub project, then collect original versus enhanced results under identical conditions. Do not invent baseline numbers or claim all NFR targets have been met.
