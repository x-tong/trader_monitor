from decimal import Decimal

import pytest

from src.adapters import PositionData
from src.models import ChangeType
from src.services.detector import PositionDetector


@pytest.fixture
def detector():
    return PositionDetector()


def make_position(symbol: str, side: str, size: Decimal) -> PositionData:
    return PositionData(
        symbol=symbol,
        side=side,
        size=size,
        entry_price=Decimal("100"),
        leverage=10,
        margin=Decimal("1000"),
        unrealized_pnl=Decimal("0"),
    )


def test_detect_new_position(detector):
    old = []
    new = [make_position("BTC/USDT", "long", Decimal("1"))]

    changes = detector.detect_changes(old, new)

    assert len(changes) == 1
    assert changes[0].change_type == ChangeType.OPEN
    assert changes[0].symbol == "BTC/USDT"


def test_detect_closed_position(detector):
    old = [make_position("BTC/USDT", "long", Decimal("1"))]
    new = []

    changes = detector.detect_changes(old, new)

    assert len(changes) == 1
    assert changes[0].change_type == ChangeType.CLOSE


def test_detect_increased_position(detector):
    old = [make_position("BTC/USDT", "long", Decimal("1"))]
    new = [make_position("BTC/USDT", "long", Decimal("2"))]

    changes = detector.detect_changes(old, new)

    assert len(changes) == 1
    assert changes[0].change_type == ChangeType.INCREASE
    assert changes[0].old_size == Decimal("1")
    assert changes[0].new_size == Decimal("2")


def test_detect_decreased_position(detector):
    old = [make_position("BTC/USDT", "long", Decimal("2"))]
    new = [make_position("BTC/USDT", "long", Decimal("1"))]

    changes = detector.detect_changes(old, new)

    assert len(changes) == 1
    assert changes[0].change_type == ChangeType.DECREASE


def test_no_change(detector):
    pos = make_position("BTC/USDT", "long", Decimal("1"))
    changes = detector.detect_changes([pos], [pos])

    assert len(changes) == 0
