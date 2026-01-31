from sqlalchemy import select
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from src.config import settings
from src.database import async_session
from src.models import Trader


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
        result = await session.execute(select(Trader).where(Trader.enabled.is_(True)))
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
        result = await session.execute(select(Trader).where(Trader.enabled.is_(True)))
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
