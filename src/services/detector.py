from dataclasses import dataclass
from decimal import Decimal

from src.adapters import PositionData
from src.models import ChangeType, PositionSide


@dataclass
class PositionChangeEvent:
    symbol: str
    side: PositionSide
    change_type: ChangeType
    old_size: Decimal | None
    new_size: Decimal | None
    price: Decimal
    leverage: int | None
    pnl: Decimal | None = None


class PositionDetector:
    def detect_changes(
        self, old_positions: list[PositionData], new_positions: list[PositionData]
    ) -> list[PositionChangeEvent]:
        changes: list[PositionChangeEvent] = []

        old_map = {(p.symbol, p.side): p for p in old_positions}
        new_map = {(p.symbol, p.side): p for p in new_positions}

        # 检测新开仓和调仓
        for key, new_pos in new_map.items():
            if key not in old_map:
                # 新开仓
                changes.append(
                    PositionChangeEvent(
                        symbol=new_pos.symbol,
                        side=PositionSide(new_pos.side),
                        change_type=ChangeType.OPEN,
                        old_size=None,
                        new_size=new_pos.size,
                        price=new_pos.entry_price,
                        leverage=new_pos.leverage,
                    )
                )
            else:
                old_pos = old_map[key]
                if new_pos.size != old_pos.size:
                    change_type = (
                        ChangeType.INCREASE if new_pos.size > old_pos.size else ChangeType.DECREASE
                    )
                    changes.append(
                        PositionChangeEvent(
                            symbol=new_pos.symbol,
                            side=PositionSide(new_pos.side),
                            change_type=change_type,
                            old_size=old_pos.size,
                            new_size=new_pos.size,
                            price=new_pos.entry_price,
                            leverage=new_pos.leverage,
                        )
                    )

        # 检测平仓
        for key, old_pos in old_map.items():
            if key not in new_map:
                changes.append(
                    PositionChangeEvent(
                        symbol=old_pos.symbol,
                        side=PositionSide(old_pos.side),
                        change_type=ChangeType.CLOSE,
                        old_size=old_pos.size,
                        new_size=None,
                        price=old_pos.entry_price,
                        leverage=old_pos.leverage,
                        pnl=old_pos.unrealized_pnl,
                    )
                )

        return changes
