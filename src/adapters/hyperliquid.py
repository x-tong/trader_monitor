from decimal import Decimal

import httpx

from src.adapters.base import BaseAdapter, PositionData
from src.models import Platform


class HyperliquidAdapter(BaseAdapter):
    platform = Platform.HYPERLIQUID
    base_url = "https://api.hyperliquid.xyz"

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)

    async def _request(self, endpoint: str, payload: dict | None = None) -> dict:
        url = f"{self.base_url}{endpoint}"
        response = await self.client.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    async def fetch_positions(self, platform_uid: str) -> list[PositionData]:
        # Hyperliquid 链上查询 API
        endpoint = "/info"
        payload = {"type": "clearinghouseState", "user": platform_uid}
        data = await self._request(endpoint, payload)

        positions = []
        for item in data.get("assetPositions", []):
            pos = item.get("position", {})
            size = Decimal(pos.get("szi", "0"))
            if size == 0:
                continue

            side = "long" if size > 0 else "short"
            positions.append(
                PositionData(
                    symbol=f"{pos['coin']}/USDT",
                    side=side,
                    size=abs(size),
                    entry_price=Decimal(pos.get("entryPx", "0")),
                    leverage=int(float(pos.get("leverage", {}).get("value", "1"))),
                    margin=Decimal(pos.get("marginUsed", "0")),
                    unrealized_pnl=Decimal(pos.get("unrealizedPnl", "0")),
                )
            )
        return positions

    async def close(self):
        await self.client.aclose()
