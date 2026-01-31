import asyncio

from src.bot import NotificationService, create_bot_application


async def main():
    # 启动通知服务（监听 Redis）
    notification_service = NotificationService()
    _notification_task = asyncio.create_task(notification_service.start())  # keep reference

    # 启动 Telegram Bot
    application = create_bot_application()

    print("Starting Telegram bot...")
    await application.run_polling()


if __name__ == "__main__":
    asyncio.run(main())
