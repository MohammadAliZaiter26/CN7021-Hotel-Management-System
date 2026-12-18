# Hotel Management System test results

## GitHub Actions on 18 December 2026

The [tested revision](https://github.com/MohammadAliZaiter26/CN7021-Hotel-Management-System/tree/e3a854669249aa5e5dc3341dc90ea8f646d149f5) passed 41 automated cases. The two workflows run on pushes and pull requests.

| Workflow | Cases | Result |
| --- | ---: | --- |
| [Python tests](https://github.com/MohammadAliZaiter26/CN7021-Hotel-Management-System/actions/runs/50413930018) | 29 | 20 service and 9 HTTP tests passed in 4.31 s on SQLite. Coverage was 471 of 589 statements in the hotel package (80%). |
| [Hotel acceptance](https://github.com/MohammadAliZaiter26/CN7021-Hotel-Management-System/actions/runs/50413930112) | 12 | All passed in 50.95 s. The workflow saved JUnit XML and seven Chrome screenshots as the acceptance-evidence artifact. |

### Reservation integrity

The [comparison](../tests/test_comparison.py) sent a new stay, a duplicate and an adjacent stay to the [original booking handler](../tests/legacy/bookings.py) and to the enhanced service on MySQL. Both accepted the first stay and another beginning on checkout day. The original function also saved the duplicate. The cumulative row counts were 1, 2, 3 in the original and 1, 1, 2 in the enhanced version. The original handler used temporary tables for the relevant columns, simulated form inputs and fixed IDs. This comparison covers the room handler only.

The [first simultaneous test](https://github.com/MohammadAliZaiter26/CN7021-Hotel-Management-System/actions/runs/50412939511) exposed a separate problem. Both MySQL sessions read the customer before competing for the room. Under REPEATABLE READ, a later ordinary query could still see the earlier snapshot. Both customers received confirmations.

The [fix](https://github.com/MohammadAliZaiter26/CN7021-Hotel-Management-System/commit/63d1b7540bccf09fe1b33305618f2548242581de) makes the overlap check read current rows under the room lock. The [rerun](https://github.com/MohammadAliZaiter26/CN7021-Hotel-Management-System/actions/runs/50413156156) left one booking, one notification and one audit record. The two customers saw one confirmation and one rejection.

### Staff, customers and operations

- Chrome, Edge and Firefox exercised booking, overlap refusal, reception, invoicing, room creation, disabled staff access and reporting against a running Flask server.
- Reception produced a single £193 invoice for two £89 nights plus £15 extra. The application refused a repeated checkout.
- Two bursts of 50 authenticated Flask test clients measured p95 search and booking times of 132.4 ms and 131.9 ms. One booking succeeded and 49 requests were refused. These measurements exclude network and browser latency.
- A local SMTP receiver captured one message after a simulated outage and retry. Local HTTPS and cookie checks passed. A MySQL dump and reload restored the booking and related records.

The [acceptance workflow](../.github/workflows/acceptance.yml) uses a disposable MySQL service. Its tests drop and recreate tables. Keep it isolated from development and production data. Safari, representative-user testing, external delivery and production uptime remain outside this evidence.

---

The original package included this earlier, narrower test record.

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
