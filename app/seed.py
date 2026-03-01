"""Seed database with sample leads."""
import random
from datetime import datetime, timedelta

from sqlalchemy import select, func

from app.database import SessionLocal
from app.models import Lead


def _random_email() -> str:
    domains = ["example.com", "test.org", "demo.io", "sample.net"]
    local = "user" + str(random.randint(1, 99999))
    return f"{local}@{random.choice(domains)}"


def _random_status() -> str:
    return random.choice(["new", "contacted", "qualified", "lost", "converted"])


def seed_leads(count: int = 50) -> int:
    """
    Insert sample leads with random emails, statuses, and created_at in the last 30 days.
    Returns the number of leads inserted.
    """
    db = SessionLocal()
    try:
        existing = db.execute(select(func.count()).select_from(Lead)).scalar() or 0
        if existing > 0:
            return 0  # Already seeded

        base = datetime.utcnow()
        for i in range(count):
            lead = Lead(
                email=_random_email(),
                status=_random_status(),
                created_at=base - timedelta(days=random.randint(0, 30)),
            )
            db.add(lead)
        db.commit()
        return count
    finally:
        db.close()


if __name__ == "__main__":
    n = seed_leads(50)
    print(f"Inserted {n} sample leads.")
