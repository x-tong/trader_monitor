import asyncio

from sqlalchemy import select

from src.database import async_session, init_db
from src.models import Trader
from src.services import MonitorService


async def main():
    await init_db()

    async with async_session() as session:
        result = await session.execute(select(Trader).where(Trader.enabled.is_(True)))
        traders = list(result.scalars().all())

    if not traders:
        print("No traders to monitor. Add traders via API first.")
        return

    print(f"Starting monitor for {len(traders)} traders...")
    service = MonitorService()
    await service.start_monitoring(traders)


if __name__ == "__main__":
    asyncio.run(main())
