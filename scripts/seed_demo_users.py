"""Idempotent Demo User Seeder — AtmoSense AI

Creates or updates default demo and admin accounts using bcrypt password hashing:
  - Username: admin | Password: admin123 | Role: admin
  - Username: demo  | Password: demo123  | Role: viewer

Run from project root:
  .venv/Scripts/python.exe scripts/seed_demo_users.py
"""
import sys, os, asyncio

# --- Make app importable from project root ---
_BACKEND = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "apps", "backend")
sys.path.insert(0, _BACKEND)

from sqlalchemy import select
from app.db.engine import AsyncSessionLocal, engine
from app.models.raw_observation import Base
from app.models.user import User
from app.auth.jwt import hash_password


async def seed_users():
    """Seeds default demo and admin user accounts into database."""
    # Ensure tables exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    accounts = [
        {"username": "admin", "email": "admin@atmosense.ai", "password": "admin123", "role": "admin"},
        {"username": "demo",  "email": "demo@atmosense.ai",  "password": "demo123",  "role": "viewer"},
    ]

    async with AsyncSessionLocal() as db:
        for acc in accounts:
            stmt = select(User).where(User.username == acc["username"])
            res = await db.execute(stmt)
            existing = res.scalars().first()

            if existing:
                existing.hashed_password = hash_password(acc["password"])
                existing.role = acc["role"]
                print(f"  [UPDATED] User '{acc['username']}' (role={acc['role']})")
            else:
                user = User(
                    username=acc["username"],
                    email=acc["email"],
                    hashed_password=hash_password(acc["password"]),
                    role=acc["role"],
                )
                db.add(user)
                print(f"  [CREATED] User '{acc['username']}' (role={acc['role']})")

        await db.commit()


if __name__ == "__main__":
    SEP = "=" * 60
    print(SEP)
    print("  AtmoSense AI -- Demo User Seeding")
    print(SEP)
    asyncio.run(seed_users())
    print(SEP)
    print("  Demo users successfully seeded.")
    print(SEP)
