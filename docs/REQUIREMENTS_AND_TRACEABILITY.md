# Requirements, acceptance criteria and traceability

Status codes: **Implemented** = feature exists in source, **Partial** = some capability exists but requirements not fully delivered, **Target** = acceptance target needing measurement/deployment.

| ID | Functional requirement | Implementation | Acceptance check |
|---|---|---|---|
| FR01 | Customer registers and logs in with email/password | Implemented: `/register`, `/login` | New account is `customer`; correct password needed |
| FR02 | Role-based authorisation for customer, receptionist, admin | Implemented: `require()` decorator | Customer receives 403 on `/admin` |
| FR03 | Search rooms by date, capacity and active availability | Implemented: `/rooms`, `available_rooms()` | Booked room omitted on overlapping dates |
| FR04 | Prevent overlapping bookings | Implemented: `create_booking()` | Sequential overlap test passes; **MySQL race test pending** |
| FR05 | Book available room and store in MySQL | Implemented: booking form + service | Booking ID, status and audit saved |
| FR06 | Customer views only own reservations | Implemented: `/bookings` | Query filters by logged-in user ID |
| FR07 | Customer cancels eligible booking | Implemented: `cancel_booking()` | Cancelled stay is bookable again |
| FR08 | Record/deliver booking & cancellation notifications | Partial: transactional outbox and CLI dispatcher | Console demo or SMTP dispatch requires scheduled invocation |
| FR09 | Administrator adds/edits rooms, rates, maintenance | Implemented: `/admin/rooms...` | Only admin can update; maintenance prevents new bookings |
| FR10 | Receptionist sees reservation/guest records | Implemented: `/reception` | Receptionist can view list of guest names/bookings |
| FR11 | Receptionist checks guests in/out | Implemented: status transitions | Confirmation→check-in→checkout permitted only for staff |
| FR12 | Generate printable invoice | Implemented: `/reception/invoices/<id>` | Room charges + extras = total; exactly one invoice |
| FR13 | Administrator creates/deactivates receptionists | Implemented | Deactivated staff denied on subsequent request |
| FR14 | Basic reporting on bookings, occupancy, invoiced revenue | Implemented (summary only) | Today's occupancy and invoiced totals are calculated |
| FR15 | Validate booking data and show error messages | Implemented | Reject past dates, invalid guests and conflicts |
| FR16 | Record audit events for key transactions | Implemented | Booking/room/staff changes insert `AuditLog` rows |

| ID | Non-functional requirement / measurable target | Validation status |
|---|---|---|
| NFR01 | 95% of room searches under 2 sec at 50 concurrent users | **Target; not measured** |
| NFR02 | Password hashing, CSRF, server-side permissions, HTTPS in production | **Partial; HTTPS requires external deployment** |
| NFR03 | Prevent double bookings under concurrent MySQL requests | **Designed; MySQL concurrency test included but not executed here** |
| NFR04 | >=99.5% monthly service uptime | **Target; requires hosting/monitoring** |
| NFR05 | 90% of test users complete core tasks without help | **Target; requires usability study** |
| NFR06 | Modular routes, service/business rules and persistence | **Implemented** |
| NFR07 | Support 100 concurrent users | **Target; load test not performed** |
| NFR08 | Atomic, consistent reservation and invoice writes | **Implemented design; SQLAlchemy unit tests** |
| NFR09 | Responsive interface in modern browsers | **Responsive CSS implemented; browser matrix not tested** |
| NFR10 | >=80% coverage of critical booking/auth logic and GitHub CI | **90% model+service line coverage measured; auth/route coverage not yet measured** |
| NFR11 | RPO 24h / RTO 4h | **Target; backups/recovery not implemented** |
| NFR12 | Access restrictions and appropriate privacy controls | **Partial; retention policy and production compliance pending** |
| NFR13 | Email downtime must not roll back booking | **Implemented via outbox; dispatcher monitoring future work** |
| NFR14 | Modular extensibility for future features | **Implemented structurally; extensibility still qualitative** |

## UML traceability

- **Use cases:** room search, booking, cancellation, check in/out, invoice, staff and room administration, reporting.
- **Class diagram:** `User`, `Room`, `Booking`, `Invoice`, `Notification`, `AuditLog`; related service modules.
- **Booking sequence:** request → validation → room lock → overlap query → booking/outbox/audit commit.
- **Cancellation sequence:** ownership/status check → update → outbox/audit commit.

## Baseline versus enhanced features

| Original baseline described/reviewed | Enhancement in this ZIP |
|---|---|
| Central Flask routing and DB operations | Dedicated ORM models and service functions |
| Basic room listing/booking | Date-based availability and transaction-safe overlap prevention |
| Administrator console with public administrator registration route in source | Customer-only public registration and CLI administrator provisioning |
| General authenticated pages | Explicit customer/receptionist/admin checks |
| Billing facility | Invoice with stored nightly room rate and extra charges |
| Existing web frontend | Responsive updated web templates; no desktop app |

**Evidence rule:** The right column describes new code. The left column must be validated against a checked-out baseline for the final academic comparison; do not substitute this table for a measured comparison.
