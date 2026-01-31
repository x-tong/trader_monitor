from sqlalchemy import select
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from src.config import settings
from src.database import async_session
from src.models import Platform, Trader


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "👋 欢迎使用 Trader Monitor!\n\n"
        "可用命令:\n"
        "/add <平台> <UID> <名称> - 添加交易员\n"
        "/remove <ID> - 删除交易员\n"
        "/list - 列出监控中的交易员\n"
        "/status - 查看所有交易员当前持仓\n"
        "/help - 帮助信息"
    )


async def add_trader(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """添加交易员: /add <平台> <UID> <名称>"""
    if not context.args or len(context.args) < 3:
        await update.message.reply_text(
            "用法: /add <平台> <UID> <名称>\n"
            "平台: okx, binance, hyperliquid\n"
            "示例: /add okx 2831B237B23802D3 CryptoKing"
        )
        return

    platform_str = context.args[0].lower()
    platform_uid = context.args[1]
    name = " ".join(context.args[2:])

    # 验证平台
    try:
        platform = Platform(platform_str)
    except ValueError:
        await update.message.reply_text(
            f"❌ 不支持的平台: {platform_str}\n支持的平台: okx, binance, hyperliquid"
        )
        return

    async with async_session() as session:
        # 检查是否已存在
        result = await session.execute(
            select(Trader).where(Trader.platform == platform, Trader.platform_uid == platform_uid)
        )
        if result.scalar_one_or_none():
            await update.message.reply_text("❌ 该交易员已存在")
            return

        trader = Trader(platform=platform, platform_uid=platform_uid, name=name)
        session.add(trader)
        await session.commit()

    await update.message.reply_text(
        f"✅ 已添加交易员\n平台: {platform.value.upper()}\nUID: {platform_uid}\n名称: {name}"
    )


async def remove_trader(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """删除交易员: /remove <ID>"""
    if not context.args:
        await update.message.reply_text("用法: /remove <ID>\n使用 /list 查看交易员 ID")
        return

    try:
        trader_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ ID 必须是数字")
        return

    async with async_session() as session:
        result = await session.execute(select(Trader).where(Trader.id == trader_id))
        trader = result.scalar_one_or_none()
        if not trader:
            await update.message.reply_text("❌ 未找到该交易员")
            return

        name = trader.name
        await session.delete(trader)
        await session.commit()

    await update.message.reply_text(f"✅ 已删除交易员: {name}")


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
        lines.append(f"{status} [ID:{t.id}] {t.name} ({t.platform.value.upper()})")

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
        "/add <平台> <UID> <名称> - 添加交易员\n"
        "/remove <ID> - 删除交易员\n"
        "/list - 列出交易员\n"
        "/status - 查看当前持仓\n"
        "/help - 显示此帮助\n\n"
        "支持平台: okx, binance, hyperliquid"
    )


def create_bot_application() -> Application:
    if not settings.telegram_bot_token:
        raise ValueError("TELEGRAM_BOT_TOKEN not configured")

    application = Application.builder().token(settings.telegram_bot_token).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("add", add_trader))
    application.add_handler(CommandHandler("remove", remove_trader))
    application.add_handler(CommandHandler("list", list_traders))
    application.add_handler(CommandHandler("status", status))
    application.add_handler(CommandHandler("help", help_command))

    return application
