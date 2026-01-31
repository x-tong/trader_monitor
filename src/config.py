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
