"""Administration CLI: initialise database, seed rooms, seed admin, process mail outbox."""
import argparse
import os
from decimal import Decimal
from dotenv import load_dotenv
from sqlalchemy import select
from werkzeug.security import generate_password_hash
from hotel.storage import build_store
from hotel.models import Room, User
from hotel.notifications import deliver_pending

load_dotenv()
parser = argparse.ArgumentParser()
parser.add_argument("command", choices=["init-db", "seed-rooms", "create-admin", "send-notifications"])
args = parser.parse_args()
db_url = os.getenv("DATABASE_URL", "sqlite:///instance/hotel_dev.db")
if db_url.startswith("sqlite:///instance/"):
    os.makedirs("instance", exist_ok=True)
engine, Factory = build_store(db_url, create_schema=True)
with Factory() as db:
    if args.command == "init-db":
        print("Database schema verified/created. For production use migrations before schema changes.")
    elif args.command == "seed-rooms":
        for number, type_, cap, price, description in [
            ("101", "Standard", 2, "89.00", "Bright double room with Wi-Fi and desk."),
            ("102", "Standard", 2, "89.00", "Comfortable twin room with Wi-Fi."),
            ("201", "Deluxe", 3, "139.00", "Spacious room with lounge corner."),
            ("301", "Suite", 4, "229.00", "Premium family suite with two bedrooms."),
        ]:
            if not db.scalar(select(Room).where(Room.number == number)):
                db.add(Room(number=number, room_type=type_, capacity=cap, nightly_rate=Decimal(price), description=description))
        db.commit()
        print("Demonstration rooms available.")
    elif args.command == "create-admin":
        email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        password = os.getenv("ADMIN_PASSWORD", "")
        if "@" not in email or len(password) < 12:
            raise SystemExit("Set ADMIN_EMAIL and ADMIN_PASSWORD (12+ characters) in .env first.")
        if db.scalar(select(User).where(User.email == email)):
            raise SystemExit("Email already registered; existing accounts are never promoted automatically.")
        db.add(User(name=os.getenv("ADMIN_NAME", "Hotel Administrator")[:100], email=email,
                    password_hash=generate_password_hash(password), role="admin"))
        db.commit()
        print("Administrator created. Remove ADMIN_PASSWORD from your .env after setup.")
    elif args.command == "send-notifications":
        print(deliver_pending(db))
