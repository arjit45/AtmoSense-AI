"""Development and test dataset seeder script."""
import asyncio

from app.db.engine import AsyncSessionLocal


async def seed_data() -> None:
    async with AsyncSessionLocal() as session:
        # Seed test stations and initial model entries
        await session.commit()

if __name__ == "__main__":
    asyncio.run(seed_data())
