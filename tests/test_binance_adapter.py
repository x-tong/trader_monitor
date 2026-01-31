from unittest.mock import AsyncMock, patch

import pytest

from src.adapters.binance import BinanceAdapter


@pytest.fixture
def adapter():
    return BinanceAdapter()


@pytest.fixture
def mock_response():
    return {
        "data": {
            "otherPositionRetList": [
                {
                    "symbol": "BTCUSDT",
                    "positionSide": "LONG",
                    "positionAmount": "1.5",
                    "entryPrice": "98000",
                    "leverage": 10,
                    "isolatedMargin": "14700",
                    "unrealizedProfit": "500",
                }
            ]
        }
    }


async def test_fetch_positions_success(adapter, mock_response):
    with patch.object(adapter, "_request", new_callable=AsyncMock) as mock_request:
        mock_request.return_value = mock_response
        positions = await adapter.fetch_positions("test_uid")

        assert len(positions) == 1
        assert positions[0].symbol == "BTCUSDT"
        assert positions[0].side == "long"
