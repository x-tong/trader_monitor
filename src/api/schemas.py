from decimal import Decimal

from pydantic import BaseModel

from src.models import ChangeType, Platform, PositionSide


class TraderCreate(BaseModel):
    platform: Platform
    platform_uid: str
    name: str
    avatar_url: str | None = None


class TraderResponse(BaseModel):
    id: int
    platform: Platform
    platform_uid: str
    name: str
    avatar_url: str | None
    enabled: bool

    class Config:
        from_attributes = True


class PositionResponse(BaseModel):
    id: int
    symbol: str
    side: PositionSide
    size: Decimal
    entry_price: Decimal
    leverage: int
    margin: Decimal
    unrealized_pnl: Decimal

    class Config:
        from_attributes = True


class TraderWithPositions(TraderResponse):
    positions: list[PositionResponse] = []


class PositionChangeResponse(BaseModel):
    id: int
    symbol: str
    side: PositionSide
    change_type: ChangeType
    old_size: Decimal | None
    new_size: Decimal | None
    price: Decimal
    created_at: str

    class Config:
        from_attributes = True
