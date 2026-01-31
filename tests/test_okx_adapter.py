from unittest.mock import AsyncMock, patch

import pytest

from src.adapters.okx import OKXAdapter


@pytest.fixture
def adapter():
    return OKXAdapter()


@pytest.fixture
def mock_response():
    return {
        "code": "0",
        "data": [
            {
                "instId": "BTC-USDT-SWAP",
                "posSide": "long",
                "pos": "1.5",
                "avgPx": "98000",
                "lever": "10",
                "margin": "14700",
                "upl": "500",
            }
        ],
    }


async def test_fetch_positions_success(adapter, mock_response):
    with patch.object(adapter, "_request", new_callable=AsyncMock) as mock_request:
        mock_request.return_value = mock_response
        positions = await adapter.fetch_positions("test_uid")

        assert len(positions) == 1
        assert positions[0].symbol == "BTC-USDT-SWAP"
        assert positions[0].side == "long"


async def test_parse_symbol(adapter):
    assert adapter._parse_symbol("BTC-USDT-SWAP") == "BTC/USDT"
    assert adapter._parse_symbol("ETH-USDT-SWAP") == "ETH/USDT"
