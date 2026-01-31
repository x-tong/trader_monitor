import asyncio
from contextlib import asynccontextmanager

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
