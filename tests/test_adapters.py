from decimal import Decimal

import pytest

from src.adapters.base import BaseAdapter, PositionData
from src.models import Platform


class MockAdapter(BaseAdapter):
    platform = Platform.OKX

    async def fetch_positions(self, platform_uid: str) -> list[PositionData]:
        return [
            PositionData(
                symbol="BTC/USDT",
                side="long",
                size=Decimal("1.0"),
                entry_price=Decimal("98000"),
                leverage=10,
                margin=Decimal("9800"),
                unrealized_pnl=Decimal("100"),
            )
        ]


@pytest.fixture
def adapter():
    return MockAdapter()


async def test_fetch_positions(adapter):
    positions = await adapter.fetch_positions("test_uid")
    assert len(positions) == 1
    assert positions[0].symbol == "BTC/USDT"


def test_position_data_model():
    data = PositionData(
        symbol="ETH/USDT",
        side="short",
        size=Decimal("10"),
        entry_price=Decimal("3000"),
        leverage=5,
        margin=Decimal("6000"),
        unrealized_pnl=Decimal("-50"),
    )
    assert data.side == "short"
