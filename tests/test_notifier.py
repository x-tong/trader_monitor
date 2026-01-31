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
