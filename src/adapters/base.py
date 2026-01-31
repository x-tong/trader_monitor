from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal

from src.models import Platform


@dataclass
class PositionData:
    symbol: str
    side: str  # "long" or "short"
    size: Decimal
    entry_price: Decimal
    leverage: int
    margin: Decimal
    unrealized_pnl: Decimal


class BaseAdapter(ABC):
    platform: Platform

    @abstractmethod
    async def fetch_positions(self, platform_uid: str) -> list[PositionData]:
        """获取交易员的当前持仓"""
        pass
