import asyncio
import json

import redis.asyncio as redis

from src.adapters import BaseAdapter, BinanceAdapter, HyperliquidAdapter, OKXAdapter, PositionData
from src.config import settings
from src.models import Platform, Trader
from src.services.detector import PositionChangeEvent, PositionDetector

redis_client = redis.from_url(settings.redis_url)


def get_adapter(platform: Platform) -> BaseAdapter:
    adapters: dict[Platform, type[BaseAdapter]] = {
        Platform.OKX: OKXAdapter,
        Platform.BINANCE: BinanceAdapter,
        Platform.HYPERLIQUID: HyperliquidAdapter,
    }
    return adapters[platform]()


class MonitorService:
    def __init__(self):
        self._detector = PositionDetector()
        self._position_cache: dict[int, list[PositionData]] = {}
        self._running = False

    async def check_trader(self, trader: Trader) -> list[PositionChangeEvent]:
        adapter = get_adapter(trader.platform)
        try:
            new_positions = await adapter.fetch_positions(trader.platform_uid)
            old_positions = self._position_cache.get(trader.id, [])

            changes = self._detector.detect_changes(old_positions, new_positions)

            if changes:
                self._position_cache[trader.id] = new_positions
                await self._publish_changes(trader, changes)

            return changes
        finally:
            await adapter.close()

    async def _publish_changes(self, trader: Trader, changes: list[PositionChangeEvent]) -> None:
        for change in changes:
            event = {
                "trader_id": trader.id,
                "trader_name": trader.name,
                "platform": trader.platform.value,
                "symbol": change.symbol,
                "side": change.side.value,
                "change_type": change.change_type.value,
                "old_size": str(change.old_size) if change.old_size else None,
                "new_size": str(change.new_size) if change.new_size else None,
                "price": str(change.price),
                "leverage": change.leverage,
                "pnl": str(change.pnl) if change.pnl else None,
            }
            await redis_client.publish("position_changes", json.dumps(event))

    def get_poll_interval(self, platform: Platform) -> int:
        intervals = {
            Platform.OKX: settings.okx_poll_interval,
            Platform.BINANCE: settings.binance_poll_interval,
            Platform.HYPERLIQUID: settings.hyperliquid_poll_interval,
        }
        return intervals[platform]

    async def start_monitoring(self, traders: list[Trader]) -> None:
        self._running = True
        tasks = [self._monitor_trader(trader) for trader in traders if trader.enabled]
        await asyncio.gather(*tasks)

    async def _monitor_trader(self, trader: Trader) -> None:
        interval = self.get_poll_interval(trader.platform)
        while self._running:
            try:
                await self.check_trader(trader)
            except Exception as e:
                print(f"Error monitoring {trader.name}: {e}")
            await asyncio.sleep(interval)

    def stop(self) -> None:
        self._running = False
