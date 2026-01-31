import pytest

from src.database import get_db, init_db


@pytest.fixture
async def db_session():
    await init_db()
    async for session in get_db():
        yield session


async def test_database_connection(db_session):
    result = await db_session.execute("SELECT 1")
    assert result.scalar() == 1
