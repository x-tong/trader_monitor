from decimal import Decimal
from enum import Enum

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin


class PositionSide(str, Enum):
    LONG = "long"
    SHORT = "short"


class ChangeType(str, Enum):
    OPEN = "open"
    CLOSE = "close"
    INCREASE = "increase"
    DECREASE = "decrease"


class Position(Base, TimestampMixin):
    __tablename__ = "positions"

    id: Mapped[int] = mapped_column(primary_key=True)
    trader_id: Mapped[int] = mapped_column(ForeignKey("traders.id"))
    symbol: Mapped[str] = mapped_column(String(20))
    side: Mapped[PositionSide] = mapped_column(String(10))
    size: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    entry_price: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    leverage: Mapped[int] = mapped_column()
    margin: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    unrealized_pnl: Mapped[Decimal] = mapped_column(Numeric(20, 8))

    trader: Mapped["Trader"] = relationship(back_populates="positions")


class PositionChange(Base, TimestampMixin):
    __tablename__ = "position_changes"

    id: Mapped[int] = mapped_column(primary_key=True)
    trader_id: Mapped[int] = mapped_column(ForeignKey("traders.id"))
    symbol: Mapped[str] = mapped_column(String(20))
    side: Mapped[PositionSide] = mapped_column(String(10))
    change_type: Mapped[ChangeType] = mapped_column(String(20))
    old_size: Mapped[Decimal | None] = mapped_column(Numeric(20, 8), nullable=True)
    new_size: Mapped[Decimal | None] = mapped_column(Numeric(20, 8), nullable=True)
    price: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    leverage: Mapped[int | None] = mapped_column(nullable=True)
    pnl: Mapped[Decimal | None] = mapped_column(Numeric(20, 8), nullable=True)

    trader: Mapped["Trader"] = relationship(back_populates="position_changes")


from src.models.trader import Trader  # noqa: E402, F811
