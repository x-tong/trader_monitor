from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.api.schemas import (
    PositionChangeResponse,
    TraderCreate,
    TraderResponse,
    TraderWithPositions,
)
from src.database import get_db
from src.models import PositionChange, Trader

router = APIRouter(prefix="/api")


@router.get("/traders", response_model=list[TraderResponse])
async def list_traders(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Trader))
    return result.scalars().all()


@router.get("/traders/{trader_id}", response_model=TraderWithPositions)
async def get_trader(trader_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Trader).options(selectinload(Trader.positions)).where(Trader.id == trader_id)
    )
    trader = result.scalar_one_or_none()
    if not trader:
        raise HTTPException(status_code=404, detail="Trader not found")
    return trader


@router.post("/traders", response_model=TraderResponse)
async def create_trader(trader: TraderCreate, db: AsyncSession = Depends(get_db)):
    db_trader = Trader(**trader.model_dump())
    db.add(db_trader)
    await db.commit()
    await db.refresh(db_trader)
    return db_trader


@router.delete("/traders/{trader_id}")
async def delete_trader(trader_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Trader).where(Trader.id == trader_id))
    trader = result.scalar_one_or_none()
    if not trader:
        raise HTTPException(status_code=404, detail="Trader not found")
    await db.delete(trader)
    await db.commit()
    return {"status": "deleted"}


@router.put("/traders/{trader_id}/toggle")
async def toggle_trader(trader_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Trader).where(Trader.id == trader_id))
    trader = result.scalar_one_or_none()
    if not trader:
        raise HTTPException(status_code=404, detail="Trader not found")
    trader.enabled = not trader.enabled
    await db.commit()
    return {"enabled": trader.enabled}


@router.get("/changes", response_model=list[PositionChangeResponse])
async def list_changes(limit: int = 50, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(PositionChange).order_by(PositionChange.created_at.desc()).limit(limit)
    )
    return result.scalars().all()
