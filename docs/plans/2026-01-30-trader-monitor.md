# Trader Monitor Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个加密货币交易员仓位监控系统，支持 OKX/Binance/Hyperliquid 平台，通过 Web 界面和 Telegram 实时推送仓位变动。

**Architecture:** 基于 FastAPI 的异步单体应用，使用适配器模式支持多平台数据获取。PostgreSQL 存储数据，Redis 作为内部消息队列实现 WebSocket 广播和 Telegram 通知解耦。Vue 3 前端通过 WebSocket 实时更新。

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy, asyncpg, Redis, Vue 3, Vite, Docker Compose

---

## Task 1: 项目初始化

**Files:**
- Create: `pyproject.toml`
- Create: `src/__init__.py`
- Create: `src/config.py`
- Create: `.env.example`
- Create: `.gitignore`

**Step 1: 创建 pyproject.toml**

```toml
[project]
name = "trader-monitor"
version = "0.1.0"
description = "Cryptocurrency trader position monitor"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.109.0",
    "uvicorn[standard]>=0.27.0",
    "sqlalchemy>=2.0.0",
    "asyncpg>=0.29.0",
    "redis>=5.0.0",
    "httpx>=0.26.0",
    "python-telegram-bot>=20.7",
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
    "alembic>=1.13.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=4.1.0",
    "ruff>=0.1.0",
    "mypy>=1.8.0",
]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[tool.mypy]
python_version = "3.12"
strict = true
```

**Step 2: 创建 src/config.py**

```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/trader_monitor"
    redis_url: str = "redis://localhost:6379"
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    okx_poll_interval: int = 15
    binance_poll_interval: int = 30
    hyperliquid_poll_interval: int = 10

    class Config:
        env_file = ".env"


settings = Settings()
```

**Step 3: 创建 .env.example**

```bash
DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/trader_monitor
REDIS_URL=redis://redis:6379
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
OKX_POLL_INTERVAL=15
BINANCE_POLL_INTERVAL=30
HYPERLIQUID_POLL_INTERVAL=10
```

**Step 4: 创建 .gitignore**

```gitignore
__pycache__/
*.py[cod]
.venv/
.env
*.egg-info/
dist/
.mypy_cache/
.pytest_cache/
.ruff_cache/
.coverage
htmlcov/
node_modules/
web/dist/
```

**Step 5: 创建 src/__init__.py**

```python
# Trader Monitor
```

**Step 6: 初始化 uv 环境并安装依赖**

Run: `cd /home/dev/workspace/trader_monitor && uv sync`
Expected: 依赖安装成功

**Step 7: Commit**

```bash
git init
git add pyproject.toml src/ .env.example .gitignore
git commit -m "feat: initialize project with dependencies and config"
```

---

## Task 2: 数据模型

**Files:**
- Create: `src/models/__init__.py`
- Create: `src/models/base.py`
- Create: `src/models/trader.py`
- Create: `src/models/position.py`
- Create: `tests/__init__.py`
- Create: `tests/test_models.py`

**Step 1: 创建 src/models/base.py**

```python
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

**Step 2: 创建 src/models/trader.py**

```python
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
```

**Step 3: 创建 src/models/position.py**

```python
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
```

**Step 4: 创建 src/models/__init__.py**

```python
from src.models.base import Base
from src.models.position import ChangeType, Position, PositionChange, PositionSide
from src.models.trader import Platform, Trader

__all__ = [
    "Base",
    "ChangeType",
    "Platform",
    "Position",
    "PositionChange",
    "PositionSide",
    "Trader",
]
```

**Step 5: 创建 tests/__init__.py**

```python
# Tests
```

**Step 6: 创建 tests/test_models.py（失败测试）**

```python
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
```

**Step 7: 运行测试验证通过**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_models.py -v`
Expected: 3 passed

**Step 8: Commit**

```bash
git add src/models/ tests/
git commit -m "feat: add data models for Trader, Position, PositionChange"
```

---

## Task 3: 数据库连接与会话管理

**Files:**
- Create: `src/database.py`
- Create: `tests/test_database.py`

**Step 1: 创建 tests/test_database.py（失败测试）**

```python
import pytest

from src.database import get_db, init_db


@pytest.fixture
async def db_session():
    await init_db()
    async for session in get_db():
        yield session


async def test_database_connection(db_session):
    result = await db_session.execute("SELECT 1")
    assert result.scalar() == 1
```

**Step 2: 运行测试验证失败**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_database.py -v`
Expected: FAIL，模块不存在

**Step 3: 创建 src/database.py**

```python
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.config import settings
from src.models import Base

engine = create_async_engine(settings.database_url, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session
```

**Step 4: 运行测试**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_database.py -v`
Expected: 需要数据库运行，跳过或标记为 integration test

**Step 5: Commit**

```bash
git add src/database.py tests/test_database.py
git commit -m "feat: add database connection and session management"
```

---

## Task 4: 适配器基类

**Files:**
- Create: `src/adapters/__init__.py`
- Create: `src/adapters/base.py`
- Create: `tests/test_adapters.py`

**Step 1: 创建 tests/test_adapters.py（失败测试）**

```python
from decimal import Decimal

import pytest

from src.adapters.base import BaseAdapter, PositionData
from src.models import Platform


class MockAdapter(BaseAdapter):
    platform = Platform.OKX

    async def fetch_positions(self, platform_uid: str) -> list[PositionData]:
        return [
            PositionData(
                symbol="BTC/USDT",
                side="long",
                size=Decimal("1.0"),
                entry_price=Decimal("98000"),
                leverage=10,
                margin=Decimal("9800"),
                unrealized_pnl=Decimal("100"),
            )
        ]


@pytest.fixture
def adapter():
    return MockAdapter()


async def test_fetch_positions(adapter):
    positions = await adapter.fetch_positions("test_uid")
    assert len(positions) == 1
    assert positions[0].symbol == "BTC/USDT"


def test_position_data_model():
    data = PositionData(
        symbol="ETH/USDT",
        side="short",
        size=Decimal("10"),
        entry_price=Decimal("3000"),
        leverage=5,
        margin=Decimal("6000"),
        unrealized_pnl=Decimal("-50"),
    )
    assert data.side == "short"
```

**Step 2: 运行测试验证失败**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_adapters.py -v`
Expected: FAIL，模块不存在

**Step 3: 创建 src/adapters/base.py**

```python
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
```

**Step 4: 创建 src/adapters/__init__.py**

```python
from src.adapters.base import BaseAdapter, PositionData

__all__ = ["BaseAdapter", "PositionData"]
```

**Step 5: 运行测试验证通过**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_adapters.py -v`
Expected: 2 passed

**Step 6: Commit**

```bash
git add src/adapters/ tests/test_adapters.py
git commit -m "feat: add adapter base class and PositionData model"
```

---

## Task 5: OKX 适配器

**Files:**
- Create: `src/adapters/okx.py`
- Modify: `src/adapters/__init__.py`
- Create: `tests/test_okx_adapter.py`

**Step 1: 创建 tests/test_okx_adapter.py（失败测试）**

```python
from unittest.mock import AsyncMock, patch

import pytest

from src.adapters.okx import OKXAdapter


@pytest.fixture
def adapter():
    return OKXAdapter()


@pytest.fixture
def mock_response():
    return {
        "code": "0",
        "data": [
            {
                "instId": "BTC-USDT-SWAP",
                "posSide": "long",
                "pos": "1.5",
                "avgPx": "98000",
                "lever": "10",
                "margin": "14700",
                "upl": "500",
            }
        ],
    }


async def test_fetch_positions_success(adapter, mock_response):
    with patch.object(adapter, "_request", new_callable=AsyncMock) as mock_request:
        mock_request.return_value = mock_response
        positions = await adapter.fetch_positions("test_uid")

        assert len(positions) == 1
        assert positions[0].symbol == "BTC-USDT-SWAP"
        assert positions[0].side == "long"


async def test_parse_symbol(adapter):
    assert adapter._parse_symbol("BTC-USDT-SWAP") == "BTC/USDT"
    assert adapter._parse_symbol("ETH-USDT-SWAP") == "ETH/USDT"
```

**Step 2: 运行测试验证失败**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_okx_adapter.py -v`
Expected: FAIL，模块不存在

**Step 3: 创建 src/adapters/okx.py**

```python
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
```

**Step 4: 更新 src/adapters/__init__.py**

```python
from src.adapters.base import BaseAdapter, PositionData
from src.adapters.okx import OKXAdapter

__all__ = ["BaseAdapter", "OKXAdapter", "PositionData"]
```

**Step 5: 运行测试验证通过**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_okx_adapter.py -v`
Expected: 2 passed

**Step 6: Commit**

```bash
git add src/adapters/ tests/test_okx_adapter.py
git commit -m "feat: add OKX adapter for fetching trader positions"
```

---

## Task 6: Binance 适配器

**Files:**
- Create: `src/adapters/binance.py`
- Modify: `src/adapters/__init__.py`
- Create: `tests/test_binance_adapter.py`

**Step 1: 创建 tests/test_binance_adapter.py（失败测试）**

```python
from unittest.mock import AsyncMock, patch

import pytest

from src.adapters.binance import BinanceAdapter


@pytest.fixture
def adapter():
    return BinanceAdapter()


@pytest.fixture
def mock_response():
    return {
        "data": {
            "otherPositionRetList": [
                {
                    "symbol": "BTCUSDT",
                    "positionSide": "LONG",
                    "positionAmount": "1.5",
                    "entryPrice": "98000",
                    "leverage": 10,
                    "isolatedMargin": "14700",
                    "unrealizedProfit": "500",
                }
            ]
        }
    }


async def test_fetch_positions_success(adapter, mock_response):
    with patch.object(adapter, "_request", new_callable=AsyncMock) as mock_request:
        mock_request.return_value = mock_response
        positions = await adapter.fetch_positions("test_uid")

        assert len(positions) == 1
        assert positions[0].symbol == "BTCUSDT"
        assert positions[0].side == "long"
```

**Step 2: 运行测试验证失败**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_binance_adapter.py -v`
Expected: FAIL，模块不存在

**Step 3: 创建 src/adapters/binance.py**

```python
from decimal import Decimal

import httpx

from src.adapters.base import BaseAdapter, PositionData
from src.models import Platform


class BinanceAdapter(BaseAdapter):
    platform = Platform.BINANCE
    base_url = "https://www.binance.com"

    def __init__(self):
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            },
        )

    async def _request(self, endpoint: str, params: dict | None = None) -> dict:
        url = f"{self.base_url}{endpoint}"
        response = await self.client.get(url, params=params)
        response.raise_for_status()
        return response.json()

    async def fetch_positions(self, platform_uid: str) -> list[PositionData]:
        # Binance 跟单页面 API
        endpoint = "/bapi/futures/v1/friendly/future/copy-trade/lead-portfolio/position-detail"
        params = {"portfolioId": platform_uid}
        data = await self._request(endpoint, params)

        positions = []
        for item in data.get("data", {}).get("otherPositionRetList", []):
            positions.append(
                PositionData(
                    symbol=item["symbol"],
                    side=item["positionSide"].lower(),
                    size=Decimal(str(item["positionAmount"])),
                    entry_price=Decimal(str(item["entryPrice"])),
                    leverage=int(item["leverage"]),
                    margin=Decimal(str(item["isolatedMargin"])),
                    unrealized_pnl=Decimal(str(item["unrealizedProfit"])),
                )
            )
        return positions

    async def close(self):
        await self.client.aclose()
```

**Step 4: 更新 src/adapters/__init__.py**

```python
from src.adapters.base import BaseAdapter, PositionData
from src.adapters.binance import BinanceAdapter
from src.adapters.okx import OKXAdapter

__all__ = ["BaseAdapter", "BinanceAdapter", "OKXAdapter", "PositionData"]
```

**Step 5: 运行测试验证通过**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_binance_adapter.py -v`
Expected: 1 passed

**Step 6: Commit**

```bash
git add src/adapters/ tests/test_binance_adapter.py
git commit -m "feat: add Binance adapter for fetching trader positions"
```

---

## Task 7: Hyperliquid 适配器

**Files:**
- Create: `src/adapters/hyperliquid.py`
- Modify: `src/adapters/__init__.py`
- Create: `tests/test_hyperliquid_adapter.py`

**Step 1: 创建 tests/test_hyperliquid_adapter.py（失败测试）**

```python
from unittest.mock import AsyncMock, patch

import pytest

from src.adapters.hyperliquid import HyperliquidAdapter


@pytest.fixture
def adapter():
    return HyperliquidAdapter()


@pytest.fixture
def mock_response():
    return {
        "assetPositions": [
            {
                "position": {
                    "coin": "BTC",
                    "szi": "1.5",
                    "entryPx": "98000",
                    "leverage": {"value": "10"},
                    "marginUsed": "14700",
                    "unrealizedPnl": "500",
                }
            }
        ]
    }


async def test_fetch_positions_success(adapter, mock_response):
    with patch.object(adapter, "_request", new_callable=AsyncMock) as mock_request:
        mock_request.return_value = mock_response
        positions = await adapter.fetch_positions("0x1234567890abcdef")

        assert len(positions) == 1
        assert positions[0].symbol == "BTC/USDT"
        assert positions[0].side == "long"
```

**Step 2: 运行测试验证失败**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_hyperliquid_adapter.py -v`
Expected: FAIL，模块不存在

**Step 3: 创建 src/adapters/hyperliquid.py**

```python
from decimal import Decimal

import httpx

from src.adapters.base import BaseAdapter, PositionData
from src.models import Platform


class HyperliquidAdapter(BaseAdapter):
    platform = Platform.HYPERLIQUID
    base_url = "https://api.hyperliquid.xyz"

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)

    async def _request(self, endpoint: str, payload: dict | None = None) -> dict:
        url = f"{self.base_url}{endpoint}"
        response = await self.client.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    async def fetch_positions(self, platform_uid: str) -> list[PositionData]:
        # Hyperliquid 链上查询 API
        endpoint = "/info"
        payload = {"type": "clearinghouseState", "user": platform_uid}
        data = await self._request(endpoint, payload)

        positions = []
        for item in data.get("assetPositions", []):
            pos = item.get("position", {})
            size = Decimal(pos.get("szi", "0"))
            if size == 0:
                continue

            side = "long" if size > 0 else "short"
            positions.append(
                PositionData(
                    symbol=f"{pos['coin']}/USDT",
                    side=side,
                    size=abs(size),
                    entry_price=Decimal(pos.get("entryPx", "0")),
                    leverage=int(float(pos.get("leverage", {}).get("value", "1"))),
                    margin=Decimal(pos.get("marginUsed", "0")),
                    unrealized_pnl=Decimal(pos.get("unrealizedPnl", "0")),
                )
            )
        return positions

    async def close(self):
        await self.client.aclose()
```

**Step 4: 更新 src/adapters/__init__.py**

```python
from src.adapters.base import BaseAdapter, PositionData
from src.adapters.binance import BinanceAdapter
from src.adapters.hyperliquid import HyperliquidAdapter
from src.adapters.okx import OKXAdapter

__all__ = [
    "BaseAdapter",
    "BinanceAdapter",
    "HyperliquidAdapter",
    "OKXAdapter",
    "PositionData",
]
```

**Step 5: 运行测试验证通过**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_hyperliquid_adapter.py -v`
Expected: 1 passed

**Step 6: Commit**

```bash
git add src/adapters/ tests/test_hyperliquid_adapter.py
git commit -m "feat: add Hyperliquid adapter for fetching trader positions"
```

---

## Task 8: 仓位变动检测服务

**Files:**
- Create: `src/services/__init__.py`
- Create: `src/services/detector.py`
- Create: `tests/test_detector.py`

**Step 1: 创建 tests/test_detector.py（失败测试）**

```python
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
```

**Step 2: 运行测试验证失败**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_detector.py -v`
Expected: FAIL，模块不存在

**Step 3: 创建 src/services/detector.py**

```python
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
```

**Step 4: 创建 src/services/__init__.py**

```python
from src.services.detector import PositionChangeEvent, PositionDetector

__all__ = ["PositionChangeEvent", "PositionDetector"]
```

**Step 5: 运行测试验证通过**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_detector.py -v`
Expected: 5 passed

**Step 6: Commit**

```bash
git add src/services/ tests/test_detector.py
git commit -m "feat: add position change detector service"
```

---

## Task 9: 监控服务

**Files:**
- Create: `src/services/monitor.py`
- Modify: `src/services/__init__.py`
- Create: `tests/test_monitor.py`

**Step 1: 创建 tests/test_monitor.py（失败测试）**

```python
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.adapters import PositionData
from src.models import Platform, Trader
from src.services.monitor import MonitorService


@pytest.fixture
def mock_trader():
    trader = MagicMock(spec=Trader)
    trader.id = 1
    trader.platform = Platform.OKX
    trader.platform_uid = "test_uid"
    trader.name = "Test Trader"
    return trader


@pytest.fixture
def mock_positions():
    return [
        PositionData(
            symbol="BTC/USDT",
            side="long",
            size=Decimal("1"),
            entry_price=Decimal("98000"),
            leverage=10,
            margin=Decimal("9800"),
            unrealized_pnl=Decimal("100"),
        )
    ]


async def test_monitor_detects_new_position(mock_trader, mock_positions):
    with (
        patch("src.services.monitor.get_adapter") as mock_get_adapter,
        patch("src.services.monitor.redis_client") as mock_redis,
    ):
        mock_adapter = AsyncMock()
        mock_adapter.fetch_positions.return_value = mock_positions
        mock_get_adapter.return_value = mock_adapter

        service = MonitorService()
        service._position_cache[mock_trader.id] = []

        changes = await service.check_trader(mock_trader)

        assert len(changes) == 1
        mock_redis.publish.assert_called_once()
```

**Step 2: 运行测试验证失败**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_monitor.py -v`
Expected: FAIL，模块不存在

**Step 3: 创建 src/services/monitor.py**

```python
import asyncio
import json
from typing import Any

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

    async def _publish_changes(
        self, trader: Trader, changes: list[PositionChangeEvent]
    ) -> None:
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
```

**Step 4: 更新 src/services/__init__.py**

```python
from src.services.detector import PositionChangeEvent, PositionDetector
from src.services.monitor import MonitorService, get_adapter

__all__ = ["MonitorService", "PositionChangeEvent", "PositionDetector", "get_adapter"]
```

**Step 5: 运行测试验证通过**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_monitor.py -v`
Expected: 1 passed

**Step 6: Commit**

```bash
git add src/services/ tests/test_monitor.py
git commit -m "feat: add monitor service for tracking trader positions"
```

---

## Task 10: Telegram 通知服务

**Files:**
- Create: `src/bot/__init__.py`
- Create: `src/bot/notifier.py`
- Create: `tests/test_notifier.py`

**Step 1: 创建 tests/test_notifier.py（失败测试）**

```python
from decimal import Decimal

import pytest

from src.models import ChangeType, PositionSide
from src.bot.notifier import format_message


def test_format_open_message():
    event = {
        "trader_name": "BTC星辰",
        "platform": "okx",
        "symbol": "SOL/USDT",
        "side": "long",
        "change_type": "open",
        "new_size": "100",
        "price": "142.35",
        "leverage": 20,
    }
    message = format_message(event)

    assert "🟢 开仓通知" in message
    assert "BTC星辰" in message
    assert "SOL/USDT" in message
    assert "Long" in message


def test_format_close_message():
    event = {
        "trader_name": "CryptoKing",
        "platform": "binance",
        "symbol": "ARB/USDT",
        "side": "short",
        "change_type": "close",
        "old_size": "1000",
        "price": "1.12",
        "leverage": 5,
        "pnl": "890",
    }
    message = format_message(event)

    assert "🔴 平仓通知" in message
    assert "+$890" in message
```

**Step 2: 运行测试验证失败**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_notifier.py -v`
Expected: FAIL，模块不存在

**Step 3: 创建 src/bot/notifier.py**

```python
import asyncio
import json

import redis.asyncio as redis
from telegram import Bot

from src.config import settings

bot = Bot(token=settings.telegram_bot_token) if settings.telegram_bot_token else None


def format_message(event: dict) -> str:
    change_type = event["change_type"]
    trader_name = event["trader_name"]
    platform = event["platform"].upper()
    symbol = event["symbol"]
    side = "Long 🟩" if event["side"] == "long" else "Short 🟥"
    leverage = event.get("leverage", "-")
    price = event.get("price", "-")

    if change_type == "open":
        new_size = event.get("new_size", "-")
        return f"""🟢 开仓通知

交易员: {trader_name} ({platform})
币种: {symbol}
方向: {side}
杠杆: {leverage}x
仓位: ${new_size}
开仓价: ${price}
"""

    elif change_type == "close":
        pnl = event.get("pnl")
        pnl_str = f"+${pnl}" if pnl and float(pnl) >= 0 else f"-${abs(float(pnl or 0))}"
        return f"""🔴 平仓通知

交易员: {trader_name} ({platform})
币种: {symbol}
方向: {side}
平仓价: ${price}
盈亏: {pnl_str}
"""

    elif change_type in ("increase", "decrease"):
        old_size = event.get("old_size", "-")
        new_size = event.get("new_size", "-")
        action = "加仓" if change_type == "increase" else "减仓"
        return f"""📊 调仓通知

交易员: {trader_name} ({platform})
币种: {symbol} {side}
变动: {action}
仓位: {old_size} → {new_size}
"""

    return f"未知变动类型: {change_type}"


async def send_notification(event: dict) -> None:
    if not bot or not settings.telegram_chat_id:
        return

    message = format_message(event)
    await bot.send_message(chat_id=settings.telegram_chat_id, text=message)


class NotificationService:
    def __init__(self):
        self._running = False
        self._redis = redis.from_url(settings.redis_url)

    async def start(self) -> None:
        self._running = True
        pubsub = self._redis.pubsub()
        await pubsub.subscribe("position_changes")

        while self._running:
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if message and message["type"] == "message":
                event = json.loads(message["data"])
                await send_notification(event)

    def stop(self) -> None:
        self._running = False
```

**Step 4: 创建 src/bot/__init__.py**

```python
from src.bot.notifier import NotificationService, format_message, send_notification

__all__ = ["NotificationService", "format_message", "send_notification"]
```

**Step 5: 运行测试验证通过**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_notifier.py -v`
Expected: 2 passed

**Step 6: Commit**

```bash
git add src/bot/ tests/test_notifier.py
git commit -m "feat: add Telegram notification service"
```

---

## Task 11: FastAPI 应用与 REST API

**Files:**
- Create: `src/api/__init__.py`
- Create: `src/api/routes.py`
- Create: `src/main.py`
- Create: `tests/test_api.py`

**Step 1: 创建 tests/test_api.py（失败测试）**

```python
import pytest
from httpx import AsyncClient, ASGITransport

from src.main import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def test_health_check(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_list_traders_empty(client):
    response = await client.get("/api/traders")
    assert response.status_code == 200
    assert response.json() == []
```

**Step 2: 运行测试验证失败**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_api.py -v`
Expected: FAIL，模块不存在

**Step 3: 创建 src/api/schemas.py**

```python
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
```

**Step 4: 创建 src/api/routes.py**

```python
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
from src.models import Position, PositionChange, Trader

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
```

**Step 5: 创建 src/api/__init__.py**

```python
from src.api.routes import router

__all__ = ["router"]
```

**Step 6: 创建 src/main.py**

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api import router
from src.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Trader Monitor", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}
```

**Step 7: 运行测试**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/test_api.py -v`
Expected: 需要数据库，标记为集成测试

**Step 8: Commit**

```bash
git add src/api/ src/main.py tests/test_api.py
git commit -m "feat: add FastAPI REST API for traders and positions"
```

---

## Task 12: WebSocket 实时推送

**Files:**
- Create: `src/api/websocket.py`
- Modify: `src/main.py`

**Step 1: 创建 src/api/websocket.py**

```python
import asyncio
import json
from typing import Any

import redis.asyncio as redis
from fastapi import WebSocket, WebSocketDisconnect

from src.config import settings


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict) -> None:
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass


manager = ConnectionManager()


async def redis_subscriber() -> None:
    redis_client = redis.from_url(settings.redis_url)
    pubsub = redis_client.pubsub()
    await pubsub.subscribe("position_changes")

    while True:
        message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
        if message and message["type"] == "message":
            event = json.loads(message["data"])
            await manager.broadcast(event)
        await asyncio.sleep(0.1)


async def websocket_endpoint(websocket: WebSocket) -> None:
    await manager.connect(websocket)
    try:
        while True:
            # 保持连接，等待客户端消息（心跳等）
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
```

**Step 2: 更新 src/main.py 添加 WebSocket 路由**

```python
from contextlib import asynccontextmanager
import asyncio

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from src.api import router
from src.api.websocket import redis_subscriber, websocket_endpoint
from src.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    # 启动 Redis 订阅任务
    task = asyncio.create_task(redis_subscriber())
    yield
    task.cancel()


app = FastAPI(title="Trader Monitor", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.websocket("/ws")
async def websocket_route(websocket: WebSocket):
    await websocket_endpoint(websocket)
```

**Step 3: Commit**

```bash
git add src/api/websocket.py src/main.py
git commit -m "feat: add WebSocket support for real-time position updates"
```

---

## Task 13: Telegram Bot 命令处理

**Files:**
- Create: `src/bot/handlers.py`
- Modify: `src/bot/__init__.py`

**Step 1: 创建 src/bot/handlers.py**

```python
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from src.config import settings
from src.database import async_session
from src.models import Trader
from sqlalchemy import select


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "👋 欢迎使用 Trader Monitor!\n\n"
        "可用命令:\n"
        "/status - 查看所有交易员当前持仓\n"
        "/list - 列出监控中的交易员\n"
        "/mute <时间> - 静音通知 (如: /mute 1h)\n"
        "/help - 帮助信息"
    )


async def list_traders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    async with async_session() as session:
        result = await session.execute(select(Trader).where(Trader.enabled == True))
        traders = result.scalars().all()

    if not traders:
        await update.message.reply_text("📭 暂无监控中的交易员")
        return

    lines = ["📋 监控中的交易员:\n"]
    for t in traders:
        status = "🟢" if t.enabled else "🔴"
        lines.append(f"{status} {t.name} ({t.platform.value.upper()})")

    await update.message.reply_text("\n".join(lines))


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    async with async_session() as session:
        result = await session.execute(
            select(Trader).where(Trader.enabled == True)
        )
        traders = result.scalars().all()

    if not traders:
        await update.message.reply_text("📭 暂无监控中的交易员")
        return

    # TODO: 从缓存获取实时持仓信息
    lines = ["📊 当前持仓概览:\n"]
    for t in traders:
        lines.append(f"【{t.name}】")
        lines.append("  暂无持仓数据\n")

    await update.message.reply_text("\n".join(lines))


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "🤖 Trader Monitor 帮助\n\n"
        "/start - 开始使用\n"
        "/status - 查看当前持仓\n"
        "/list - 列出交易员\n"
        "/mute <时间> - 静音 (1h, 30m, 2h)\n"
        "/help - 显示此帮助"
    )


def create_bot_application() -> Application:
    if not settings.telegram_bot_token:
        raise ValueError("TELEGRAM_BOT_TOKEN not configured")

    application = Application.builder().token(settings.telegram_bot_token).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("list", list_traders))
    application.add_handler(CommandHandler("status", status))
    application.add_handler(CommandHandler("help", help_command))

    return application
```

**Step 2: 更新 src/bot/__init__.py**

```python
from src.bot.handlers import create_bot_application
from src.bot.notifier import NotificationService, format_message, send_notification

__all__ = [
    "NotificationService",
    "create_bot_application",
    "format_message",
    "send_notification",
]
```

**Step 3: Commit**

```bash
git add src/bot/
git commit -m "feat: add Telegram bot command handlers"
```

---

## Task 14: Docker 配置

**Files:**
- Create: `Dockerfile`
- Create: `docker-compose.yml`

**Step 1: 创建 Dockerfile**

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# 安装 uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# 复制依赖文件
COPY pyproject.toml uv.lock* ./

# 安装依赖
RUN uv sync --frozen --no-dev

# 复制源代码
COPY src/ ./src/

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uv", "run", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Step 2: 创建 docker-compose.yml**

```yaml
services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/trader_monitor
      - REDIS_URL=redis://redis:6379
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID}
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_started
    restart: unless-stopped

  monitor:
    build: .
    command: uv run python -m src.run_monitor
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/trader_monitor
      - REDIS_URL=redis://redis:6379
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_started
    restart: unless-stopped

  bot:
    build: .
    command: uv run python -m src.run_bot
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/trader_monitor
      - REDIS_URL=redis://redis:6379
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID}
    depends_on:
      redis:
        condition: service_started
    restart: unless-stopped

  db:
    image: postgres:16-alpine
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
      - POSTGRES_DB=trader_monitor
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:
```

**Step 3: Commit**

```bash
git add Dockerfile docker-compose.yml
git commit -m "feat: add Docker and docker-compose configuration"
```

---

## Task 15: 启动脚本

**Files:**
- Create: `src/run_monitor.py`
- Create: `src/run_bot.py`

**Step 1: 创建 src/run_monitor.py**

```python
import asyncio

from sqlalchemy import select

from src.database import async_session, init_db
from src.models import Trader
from src.services import MonitorService


async def main():
    await init_db()

    async with async_session() as session:
        result = await session.execute(select(Trader).where(Trader.enabled == True))
        traders = list(result.scalars().all())

    if not traders:
        print("No traders to monitor. Add traders via API first.")
        return

    print(f"Starting monitor for {len(traders)} traders...")
    service = MonitorService()
    await service.start_monitoring(traders)


if __name__ == "__main__":
    asyncio.run(main())
```

**Step 2: 创建 src/run_bot.py**

```python
import asyncio

from src.bot import NotificationService, create_bot_application


async def main():
    # 启动通知服务（监听 Redis）
    notification_service = NotificationService()
    notification_task = asyncio.create_task(notification_service.start())

    # 启动 Telegram Bot
    application = create_bot_application()

    print("Starting Telegram bot...")
    await application.run_polling()


if __name__ == "__main__":
    asyncio.run(main())
```

**Step 3: Commit**

```bash
git add src/run_monitor.py src/run_bot.py
git commit -m "feat: add monitor and bot startup scripts"
```

---

## Task 16: Vue 前端初始化

**Files:**
- Create: `web/package.json`
- Create: `web/vite.config.ts`
- Create: `web/index.html`
- Create: `web/src/main.ts`
- Create: `web/src/App.vue`

**Step 1: 创建 web/package.json**

```json
{
  "name": "trader-monitor-web",
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vue-tsc && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "vue": "^3.4.0"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^5.0.0",
    "typescript": "^5.3.0",
    "vite": "^5.0.0",
    "vue-tsc": "^1.8.0"
  }
}
```

**Step 2: 创建 web/vite.config.ts**

```typescript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
      '/ws': {
        target: 'ws://localhost:8000',
        ws: true
      }
    }
  }
})
```

**Step 3: 创建 web/index.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Trader Monitor</title>
</head>
<body>
  <div id="app"></div>
  <script type="module" src="/src/main.ts"></script>
</body>
</html>
```

**Step 4: 创建 web/src/main.ts**

```typescript
import { createApp } from 'vue'
import App from './App.vue'

createApp(App).mount('#app')
```

**Step 5: 创建 web/src/App.vue**

```vue
<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'

interface Position {
  id: number
  symbol: string
  side: string
  size: string
  entry_price: string
  leverage: number
  unrealized_pnl: string
}

interface Trader {
  id: number
  platform: string
  name: string
  enabled: boolean
  positions: Position[]
}

interface PositionChange {
  trader_name: string
  platform: string
  symbol: string
  side: string
  change_type: string
  new_size?: string
  old_size?: string
  price: string
  pnl?: string
}

const traders = ref<Trader[]>([])
const changes = ref<PositionChange[]>([])
let ws: WebSocket | null = null

async function fetchTraders() {
  const res = await fetch('/api/traders')
  traders.value = await res.json()
}

function connectWebSocket() {
  ws = new WebSocket(`ws://${window.location.host}/ws`)

  ws.onmessage = (event) => {
    const change = JSON.parse(event.data)
    changes.value.unshift(change)
    if (changes.value.length > 50) {
      changes.value.pop()
    }
    fetchTraders()
  }

  ws.onclose = () => {
    setTimeout(connectWebSocket, 3000)
  }
}

onMounted(() => {
  fetchTraders()
  connectWebSocket()
})

onUnmounted(() => {
  ws?.close()
})

function getSideEmoji(side: string) {
  return side === 'long' ? '🟩' : '🟥'
}

function getChangeTypeLabel(type: string) {
  const labels: Record<string, string> = {
    open: '🟢 开仓',
    close: '🔴 平仓',
    increase: '📈 加仓',
    decrease: '📉 减仓'
  }
  return labels[type] || type
}
</script>

<template>
  <div class="container">
    <header>
      <h1>Trader Monitor</h1>
    </header>

    <section class="traders">
      <h2>监控中的交易员</h2>
      <div v-if="traders.length === 0" class="empty">暂无交易员</div>
      <div v-for="trader in traders" :key="trader.id" class="trader-card">
        <div class="trader-header">
          <span class="status" :class="{ enabled: trader.enabled }">●</span>
          <strong>{{ trader.name }}</strong>
          <span class="platform">{{ trader.platform.toUpperCase() }}</span>
        </div>
        <div class="positions">
          <div v-if="trader.positions.length === 0" class="no-position">暂无持仓</div>
          <div v-for="pos in trader.positions" :key="pos.id" class="position">
            <span>{{ pos.symbol }}</span>
            <span>{{ getSideEmoji(pos.side) }} {{ pos.side.toUpperCase() }}</span>
            <span>{{ pos.leverage }}x</span>
            <span :class="{ profit: Number(pos.unrealized_pnl) >= 0, loss: Number(pos.unrealized_pnl) < 0 }">
              ${{ pos.unrealized_pnl }}
            </span>
          </div>
        </div>
      </div>
    </section>

    <section class="changes">
      <h2>最近变动</h2>
      <div v-if="changes.length === 0" class="empty">暂无变动</div>
      <div v-for="(change, idx) in changes" :key="idx" class="change-item">
        <span class="change-type">{{ getChangeTypeLabel(change.change_type) }}</span>
        <span>{{ change.trader_name }}</span>
        <span>{{ change.symbol }}</span>
        <span v-if="change.pnl" :class="{ profit: Number(change.pnl) >= 0, loss: Number(change.pnl) < 0 }">
          ${{ change.pnl }}
        </span>
      </div>
    </section>
  </div>
</template>

<style>
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: #1a1a2e;
  color: #eee;
  min-height: 100vh;
}

.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}

header h1 {
  margin-bottom: 24px;
}

section {
  margin-bottom: 32px;
}

h2 {
  margin-bottom: 16px;
  font-size: 1.2rem;
}

.empty {
  color: #888;
  padding: 20px;
  text-align: center;
}

.trader-card {
  background: #16213e;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 12px;
}

.trader-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.status {
  color: #888;
}
.status.enabled {
  color: #4ade80;
}

.platform {
  background: #0f3460;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.8rem;
}

.positions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.position, .no-position {
  display: flex;
  gap: 16px;
  padding: 8px 12px;
  background: #0f3460;
  border-radius: 4px;
}

.no-position {
  color: #888;
}

.profit { color: #4ade80; }
.loss { color: #f87171; }

.changes {
  background: #16213e;
  border-radius: 8px;
  padding: 16px;
}

.change-item {
  display: flex;
  gap: 16px;
  padding: 8px 0;
  border-bottom: 1px solid #0f3460;
}

.change-item:last-child {
  border-bottom: none;
}

.change-type {
  min-width: 80px;
}
</style>
```

**Step 6: 创建 web/tsconfig.json**

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "module": "ESNext",
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "preserve",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true
  },
  "include": ["src/**/*.ts", "src/**/*.tsx", "src/**/*.vue"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

**Step 7: 创建 web/tsconfig.node.json**

```json
{
  "compilerOptions": {
    "composite": true,
    "skipLibCheck": true,
    "module": "ESNext",
    "moduleResolution": "bundler",
    "allowSyntheticDefaultImports": true
  },
  "include": ["vite.config.ts"]
}
```

**Step 8: 创建 web/src/vite-env.d.ts**

```typescript
/// <reference types="vite/client" />

declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent<{}, {}, any>
  export default component
}
```

**Step 9: Commit**

```bash
git add web/
git commit -m "feat: add Vue frontend for trader monitoring"
```

---

## Task 17: 更新 Docker Compose 添加前端

**Files:**
- Modify: `docker-compose.yml`
- Create: `web/Dockerfile`
- Create: `web/nginx.conf`

**Step 1: 创建 web/Dockerfile**

```dockerfile
FROM node:20-alpine AS builder

WORKDIR /app
COPY package.json ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

**Step 2: 创建 web/nginx.conf**

```nginx
server {
    listen 80;
    server_name localhost;
    root /usr/share/nginx/html;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api {
        proxy_pass http://app:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /ws {
        proxy_pass http://app:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

**Step 3: 更新 docker-compose.yml 添加 web 服务**

在 `docker-compose.yml` 的 services 中添加:

```yaml
  web:
    build: ./web
    ports:
      - "80:80"
    depends_on:
      - app
    restart: unless-stopped
```

**Step 4: Commit**

```bash
git add web/Dockerfile web/nginx.conf docker-compose.yml
git commit -m "feat: add frontend Docker configuration with nginx"
```

---

## Task 18: 运行全部测试

**Step 1: 运行 ruff 检查**

Run: `cd /home/dev/workspace/trader_monitor && uv run ruff check src/ tests/`
Expected: 无错误

**Step 2: 运行 ruff 格式化**

Run: `cd /home/dev/workspace/trader_monitor && uv run ruff format src/ tests/`
Expected: 格式化完成

**Step 3: 运行 mypy 类型检查**

Run: `cd /home/dev/workspace/trader_monitor && uv run mypy src/`
Expected: 无错误或仅有少量警告

**Step 4: 运行单元测试**

Run: `cd /home/dev/workspace/trader_monitor && uv run pytest tests/ -v --ignore=tests/test_database.py --ignore=tests/test_api.py`
Expected: 所有单元测试通过

**Step 5: Commit（如有格式修改）**

```bash
git add -A
git commit -m "chore: format code and fix lint issues"
```

---

## Task 19: 编写 README

**Files:**
- Create: `README.md`

**Step 1: 创建 README.md**

```markdown
# Trader Monitor

加密货币交易员仓位监控系统，支持 OKX、Binance、Hyperliquid 平台。

## 功能

- 实时监控多平台交易员仓位变动
- Web 界面实时展示
- Telegram 通知推送
- Docker 一键部署

## 快速开始

1. 复制环境变量文件:

```bash
cp .env.example .env
```

2. 配置 Telegram Bot:
   - 通过 @BotFather 创建 Bot 获取 token
   - 获取你的 chat_id
   - 填入 `.env` 文件

3. 启动服务:

```bash
docker compose up -d
```

4. 访问 http://localhost 查看 Web 界面

## 添加交易员

通过 API 添加监控的交易员:

```bash
curl -X POST http://localhost:8000/api/traders \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "okx",
    "platform_uid": "YOUR_TRADER_UID",
    "name": "Trader Name"
  }'
```

## 开发

```bash
# 安装依赖
uv sync

# 运行测试
uv run pytest tests/ -v

# 代码检查
uv run ruff check src/
uv run mypy src/
```

## License

MIT
```

**Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add README with setup instructions"
```

---

计划完成，共 19 个任务。
