# Case Study — Grand Horizon Hotel (fictional teaching scenario)

The Enhanced Online Hotel Management System is a browser-based application developed using Python, Flask, HTML, CSS, JavaScript and MySQL to improve reservation accuracy, customer service and hotel administration. It is based on the requirements and limitations identified while reviewing the public open-source project [contactvaibhavi/Online-Hotel-Management-System](https://github.com/contactvaibhavi/Online-Hotel-Management-System). The baseline includes room listings, reservations, an admin console and billing facilities. For this MSc case study, a fictional mid-sized establishment called Grand Horizon Hotel needs to coordinate customers, receptionists and administrators through a single web interface. Customers need to register, find rooms using dates and capacity, create reservations, review their own bookings and cancel eligible reservations. Receptionists need to see guest bookings, check guests in and out, and provide invoices, while administrators need to manage inventory, employees and operational reports. The proposed improvements address a major reservation risk by checking overlapping bookings and locking the selected room record during each MySQL reservation transaction. Additional changes introduce role-restricted endpoints, safe customer registration instead of unrestricted administrator registration, password hashing and CSRF controls, an email outbox for confirmations and cancellations, detailed booking status transitions, and a modular separation of Flask routes, service logic and SQLAlchemy persistence. The enhanced application also provides responsive HTML/CSS layouts, JavaScript form convenience, occupancy summaries and a testable software structure. The implementation illustrates advanced software engineering methods through object-oriented domain modelling, database transaction design, unit testing, automated CI checks, source versioning guidance and UML diagrams. Its goal is to reduce booking conflicts, improve information security and make future changes easier to implement and test. Results must be interpreted carefully: core booking services have been tested locally, but a complete browser deployment and a MySQL concurrency acceptance test still require execution in the target environment.

## Problem statement

Hotels require accurate information about rooms, guests, arrival/departure dates and financial charges. Weak access control or an overlap check performed outside a transaction can result in improper access or double bookings. Embedding business rules and raw database operations in one large web module also makes maintenance and systematic testing difficult.

## Target actors

1. **Customer:** registration/login, room search, book and cancel own bookings, view notifications.
2. **Receptionist:** view reservation list, check guests in/out, issue printable invoices.
3. **Administrator:** manage rooms and receptionist accounts, view operational summaries.
4. **Console/SMTP mail dispatcher:** non-human integration that processes queued notifications.

## Main success scenario — Room booking

1. The customer logs into the web application.
2. They enter arrival/departure dates, guest count and a desired room.
3. Flask verifies the session, CSRF token and submitted values.
4. The booking service starts a transaction and locks the selected room row under MySQL/InnoDB.
5. It checks capacity, maintenance status and any active booking overlap.
6. When valid, it inserts a booking, notification-outbox event and audit event, then commits.
7. The browser displays the booking. A separate outbox job can later deliver the confirmation.

**Alternative:** The booking is rejected if dates overlap an existing active booking or the room cannot accommodate the party. An unsuccessful booking rolls back any changes.

## Cancellation scenario

The customer opens their own reservations and chooses an eligible confirmed booking. The application confirms ownership, checks status/date constraints, sets the booking to cancelled and queues a cancellation event in one transaction. Overlap search ignores cancelled bookings, allowing the corresponding dates to be booked again.

## Check-in/check-out scenario

A receptionist opens the booking list and checks in a guest only within the reserved date window. At checkout, they may enter additional charges, which are combined with the captured nightly room rate and nights to create an invoice. Checkout status and invoice creation are committed together.

## Deliberate scope

The system does **not** process online payments or send automatic real emails until an SMTP service and recurring dispatcher are configured. A real hotel would additionally require compliance, backup/restore, integration and operational controls.
