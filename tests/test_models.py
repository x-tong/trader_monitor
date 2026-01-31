from decimal import Decimal

from src.models import (
    ChangeType,
    Platform,
    Position,
    PositionChange,
    PositionSide,
    Trader,
)


def test_trader_creation():
    trader = Trader(
        platform=Platform.OKX,
        platform_uid="123456",
        name="BTC星辰",
        enabled=True,
    )
    assert trader.platform == Platform.OKX
    assert trader.name == "BTC星辰"


def test_position_creation():
    position = Position(
        trader_id=1,
        symbol="BTC/USDT",
        side=PositionSide.LONG,
        size=Decimal("1.5"),
        entry_price=Decimal("98000"),
        leverage=10,
        margin=Decimal("14700"),
        unrealized_pnl=Decimal("500"),
    )
    assert position.side == PositionSide.LONG
    assert position.size == Decimal("1.5")


def test_position_change_creation():
    change = PositionChange(
        trader_id=1,
        symbol="BTC/USDT",
        side=PositionSide.LONG,
        change_type=ChangeType.OPEN,
        old_size=None,
        new_size=Decimal("1.5"),
        price=Decimal("98000"),
        leverage=10,
    )
    assert change.change_type == ChangeType.OPEN
