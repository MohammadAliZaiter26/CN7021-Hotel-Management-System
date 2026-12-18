# Project plan, engineering method and risks

## Suggested implementation plan (four one-week iterations)

| Iteration | Scope | Completion evidence |
|---|---|---|
| 1 | Fork and evaluate original Flask source, document user stories/acceptance cases and baseline defects | Repository URL, commits, screenshots, architecture evaluation |
| 2 | Introduce database schema, service layer, room availability transaction, user roles | Entity/UML model, booking tests, permission tests |
| 3 | Implement cancellation, reception check-in/out, invoice, outbox and admin reports | End-to-end scenarios, screenshots, transactional tests |
| 4 | CI, MySQL concurrency tests, performance benchmark, refactoring, report and presentation | Real CI results, test coverage, benchmark data, Git evidence |

This package already contains a demonstration implementation and documentation. **The dates and commits above are a planning suggestion, not a fabricated record of past work.**

## Example work allocation for a four-person group

1. Booking/database: locking, reservations, MySQL constraints and concurrency testing.
2. Security/backend: registration, roles, sessions, auditing and permissions.
3. Frontend/reception: responsive templates, search, check-in/out and invoices.
4. QA/documentation: automated tests, CI, UML, benchmarks, analysis and report integration.

Review changes across roles; use pull requests and meaningful commit messages. Each student should actually make and review their assigned contributions.

## Risk register

| Risk | Impact | Probability | Mitigation / verification |
|---|---|---|---|
| Two users book same room simultaneously | High | Medium | Lock room row in MySQL transaction; run parallel client test |
| Customer accesses staff data | High | Medium | Server-side role guard, identity checks, route tests |
| MySQL setup unavailable on presentation device | Medium | Medium | Prepare setup guide and Docker; separate SQLite demo is NOT MySQL proof |
| Email provider temporarily down | Medium | Medium | Transactional outbox, retry attempts, simulated console mode |
| Original repository cannot be integrated cleanly | High | Medium | Preserve original fork; integrate into `enhanced_web/`, document migration |
| Weak test coverage | High | Medium | Pytest CI and explicit coverage target; add browser and load tests |
| Missing production backups | High | Medium | Treat as unimplemented; design scheduled encrypted backup and restoration drill |
| Team contributions unclear | High | Medium | Individual Git commits, PR reviews and dated tasks |
| Deadline slippage | Medium | Medium | Small increments, explicit acceptance tests, weekly milestones |

## Measurable improvement method

- **Correctness:** Compare the number of successful overlapping booking attempts before and after implementing the MySQL row lock.
- **Access control:** Record outcomes of unauthorised GET/POST attempts against each role's endpoints.
- **Maintainability:** Count model/service/routes separation, document key functions, and measure code quality using repeatable tools.
- **Testing:** Record before/after executable tests and line coverage (not fabricated values).
- **Performance:** Conduct repeated search requests at specified load, record p50/p95 and environment details, and compare identical datasets.

## Reporting structure for the 3,000 ±10% word course report

1. Abstract and executive summary: 150 words.
2. Baseline evaluation and limitations: 500 words.
3. Requirements, use cases and acceptance criteria: 450 words.
4. Architecture/UML and design rationale: 550 words.
5. Project planning, methodology and risks: 300 words.
6. Implementation and Git contributions: 500 words.
7. Testing and measured improvements: 400 words.
8. Conclusion and future work: 150 words.

Suggested word counts total **3,000**; ensure your university template and reference style take precedence. Avoid claiming a benchmark or team contribution that has not been demonstrated.
