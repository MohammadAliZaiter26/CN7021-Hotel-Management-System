"""Transactional outbox processor; business transactions never depend on SMTP."""
import os
import smtplib
from email.message import EmailMessage
from sqlalchemy import select
from .models import Notification, User


def deliver_pending(db, *, max_count=50, mode=None):
    mode = mode or os.getenv("NOTIFY_MODE", "console")
    if mode not in {"console", "smtp"}:
        raise ValueError("NOTIFY_MODE must be console or smtp")
    pending = db.scalars(select(Notification).where(Notification.status.in_(("pending", "failed")),
                                                   Notification.attempts < 3).order_by(Notification.id).limit(max_count)).all()
    sent, failed = 0, 0
    for item in pending:
        user = db.get(User, item.user_id)
        if not user:
            item.status, item.last_error = "failed", "Recipient missing"
            item.attempts += 1
            failed += 1
            db.commit()
            continue
        msg = EmailMessage()
        msg["Subject"] = "Hotel reservation " + item.event
        msg["From"] = os.getenv("SMTP_FROM", "hotel@example.com")
        msg["To"] = user.email
        msg.set_content(f"Hello {user.name},\nYour booking #{item.booking_id} has a {item.event} event.\n")
        try:
            if mode == "smtp":
                with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "587")), timeout=10) as smtp:
                    if os.getenv("SMTP_TLS", "true").lower() == "true":
                        smtp.starttls()
                    if os.getenv("SMTP_USERNAME"):
                        smtp.login(os.environ["SMTP_USERNAME"], os.environ["SMTP_PASSWORD"])
                    smtp.send_message(msg)
            else:
                print(f"[DEMO EMAIL] To: {user.email}, booking #{item.booking_id}: {item.event}")
            item.status, item.last_error = "sent", None
            sent += 1
        except (OSError, smtplib.SMTPException, KeyError, ValueError) as exc:
            item.status, item.last_error = "failed", str(exc)[:250]
            failed += 1
        item.attempts += 1
        db.commit()
    return {"sent": sent, "failed": failed}
