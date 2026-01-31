from decimal import Decimal

import httpx

from src.adapters.base import BaseAdapter, PositionData
from src.models import Platform


class BinanceAdapter(BaseAdapter):
    platform = Platform.BINANCE
    base_url = "https://www.binance.com"

    def __init__(self):
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )

    async def _request(self, endpoint: str, params: dict | None = None) -> dict:
        url = f"{self.base_url}{endpoint}"
        response = await self.client.get(url, params=params)
        response.raise_for_status()
        return response.json()

    async def fetch_positions(self, platform_uid: str) -> list[PositionData]:
        # Binance 跟单页面 API
        endpoint = "/bapi/futures/v1/friendly/future/copy-trade/lead-portfolio/position-detail"
        params = {"portfolioId": platform_uid}
        data = await self._request(endpoint, params)

        positions = []
        for item in data.get("data", {}).get("otherPositionRetList", []):
            positions.append(
                PositionData(
                    symbol=item["symbol"],
                    side=item["positionSide"].lower(),
                    size=Decimal(str(item["positionAmount"])),
                    entry_price=Decimal(str(item["entryPrice"])),
                    leverage=int(item["leverage"]),
                    margin=Decimal(str(item["isolatedMargin"])),
                    unrealized_pnl=Decimal(str(item["unrealizedProfit"])),
                )
            )
        return positions

    async def close(self):
        await self.client.aclose()
