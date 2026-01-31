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
