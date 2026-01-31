from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.adapters import PositionData
from src.models import Platform, Trader
from src.services.monitor import MonitorService


@pytest.fixture
def mock_trader():
    trader = MagicMock(spec=Trader)
    trader.id = 1
    trader.platform = Platform.OKX
    trader.platform_uid = "test_uid"
    trader.name = "Test Trader"
    return trader


@pytest.fixture
def mock_positions():
    return [
        PositionData(
            symbol="BTC/USDT",
            side="long",
            size=Decimal("1"),
            entry_price=Decimal("98000"),
            leverage=10,
            margin=Decimal("9800"),
            unrealized_pnl=Decimal("100"),
        )
    ]


async def test_monitor_detects_new_position(mock_trader, mock_positions):
    with (
        patch("src.services.monitor.get_adapter") as mock_get_adapter,
        patch("src.services.monitor.redis_client") as mock_redis,
    ):
        mock_adapter = AsyncMock()
        mock_adapter.fetch_positions.return_value = mock_positions
        mock_get_adapter.return_value = mock_adapter

        service = MonitorService()
        service._position_cache[mock_trader.id] = []

        changes = await service.check_trader(mock_trader)

        assert len(changes) == 1
        mock_redis.publish.assert_called_once()
