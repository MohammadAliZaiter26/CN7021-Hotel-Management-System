# Integrating this implementation into the selected GitHub coursework project

**Important:** The delivered ZIP is not a GitHub fork and cannot provide fake historical development evidence. Your professor asked you to enhance an *existing* open-source project. The transparent way to establish that lineage is to fork the original project yourself and preserve its history and licence.

1. Open https://github.com/contactvaibhavi/Online-Hotel-Management-System and select **Fork** in GitHub. Clone **your own fork** to your computer.
2. Run and capture baseline evidence from the original application if possible. Record original feature behaviour, relevant file paths, test cases and limitations. Use artificial customer data.
3. Create a feature branch using `git switch -c feature/enhanced-web-booking`.
4. Copy this package's contents into an `enhanced_web/` directory inside your cloned fork, leaving the legacy original `app.py`, `templates/`, `static/` and LICENSE in place so reviewers can compare them. The enhanced application launches from `enhanced_web/run.py`.
5. Run the enhanced app as described in this package's README. Capture screenshots of functional workflows and logs of tests.
6. Commit changes in meaningful, honestly described steps. Suggested actual development progression (only after doing the work): architecture/models, booking availability, roles/security, reception/invoice, notifications, UI, testing/CI, documentation.
7. Add a clear top-level README in the fork explaining that the legacy app is under the original folders and the enhanced design is under `enhanced_web/`, documenting why a rewrite was chosen rather than an in-place patch.
8. For strongest academic traceability, port individual enhancements directly into the original application's modules or document a migration mapping, then compare corresponding original and enhanced booking/authentication workflows.

### Evidence to collect

- GitHub fork URL, commits/branches and individual team contributions.
- Initial repository state and screenshots; all findings must be reproducible rather than assumed.
- Two customers trying overlapping dates: one booking succeeds and the other is rejected.
- Customer denied access to `/admin` and `/reception`, while authorised staff can use their workflows.
- Cancellation releases availability, notification is recorded, check-out generates an invoice.
- MySQL test database, successful concurrent request test, pytest results and actual coverage report.
- Relevant UML diagrams, data model and before/after architecture explanation.

### Baseline source observations used in design

The original public `app.py` includes a public registration route that inserts into an `admins` table and contains a large collection of Flask routes with database operations. See the original source at:
https://raw.githubusercontent.com/contactvaibhavi/Online-Hotel-Management-System/master/app.py

Treat a claimed improvement as demonstrated only after implementing, testing and comparing its behaviour.
