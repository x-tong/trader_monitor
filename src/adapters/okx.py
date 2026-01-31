from decimal import Decimal

import httpx

from src.adapters.base import BaseAdapter, PositionData
from src.models import Platform


class OKXAdapter(BaseAdapter):
    platform = Platform.OKX
    base_url = "https://www.okx.com"

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)

    async def _request(self, endpoint: str, params: dict | None = None) -> dict:
        url = f"{self.base_url}{endpoint}"
        response = await self.client.get(url, params=params)
        response.raise_for_status()
        return response.json()

    async def fetch_positions(self, platform_uid: str) -> list[PositionData]:
        # OKX 跟单 API 端点
        endpoint = f"/api/v5/copytrading/public-lead-traders/{platform_uid}/positions"
        data = await self._request(endpoint)

        if data.get("code") != "0":
            return []

        positions = []
        for item in data.get("data", []):
            positions.append(
                PositionData(
                    symbol=item["instId"],
                    side=item["posSide"],
                    size=Decimal(item["pos"]),
                    entry_price=Decimal(item["avgPx"]),
                    leverage=int(item["lever"]),
                    margin=Decimal(item["margin"]),
                    unrealized_pnl=Decimal(item["upl"]),
                )
            )
        return positions

    def _parse_symbol(self, inst_id: str) -> str:
        """将 OKX 合约 ID 转换为通用格式"""
        # BTC-USDT-SWAP -> BTC/USDT
        parts = inst_id.split("-")
        if len(parts) >= 2:
            return f"{parts[0]}/{parts[1]}"
        return inst_id

    async def close(self):
        await self.client.aclose()
