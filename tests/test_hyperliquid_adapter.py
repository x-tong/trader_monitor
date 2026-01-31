from unittest.mock import AsyncMock, patch

import pytest

from src.adapters.hyperliquid import HyperliquidAdapter


@pytest.fixture
def adapter():
    return HyperliquidAdapter()


@pytest.fixture
def mock_response():
    return {
        "assetPositions": [
            {
                "position": {
                    "coin": "BTC",
                    "szi": "1.5",
                    "entryPx": "98000",
                    "leverage": {"value": "10"},
                    "marginUsed": "14700",
                    "unrealizedPnl": "500",
                }
            }
        ]
    }


async def test_fetch_positions_success(adapter, mock_response):
    with patch.object(adapter, "_request", new_callable=AsyncMock) as mock_request:
        mock_request.return_value = mock_response
        positions = await adapter.fetch_positions("0x1234567890abcdef")

        assert len(positions) == 1
        assert positions[0].symbol == "BTC/USDT"
        assert positions[0].side == "long"
