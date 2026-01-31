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
