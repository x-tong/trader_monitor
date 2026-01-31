from enum import Enum

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin


class Platform(str, Enum):
    OKX = "okx"
    BINANCE = "binance"
    HYPERLIQUID = "hyperliquid"


class Trader(Base, TimestampMixin):
    __tablename__ = "traders"

    id: Mapped[int] = mapped_column(primary_key=True)
    platform: Mapped[Platform] = mapped_column(String(20))
    platform_uid: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(100))
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    positions: Mapped[list["Position"]] = relationship(back_populates="trader")
    position_changes: Mapped[list["PositionChange"]] = relationship(back_populates="trader")


from src.models.position import Position, PositionChange  # noqa: E402
