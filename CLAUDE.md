# Trader Monitor

## WHAT
加密货币交易员仓位监控系统。监控 OKX/Binance/Hyperliquid 平台的交易员持仓变动，通过 Web 和 Telegram 实时推送。

## WHY
跟踪知名交易员的仓位变化，辅助交易决策。

## HOW

### 架构
- **后端**: FastAPI 异步单体应用
- **数据库**: PostgreSQL (asyncpg)
- **消息队列**: Redis pub/sub
- **前端**: Vue 3 + Vite
- **部署**: Docker Compose

### 环境
- **Python虚拟化**: uv
- **容器**: orb-stack(docker)

### 核心模块
- `src/adapters/` - 平台适配器（OKX, Binance, Hyperliquid）
- `src/services/` - 监控服务、变动检测
- `src/bot/` - Telegram 通知
- `src/api/` - REST + WebSocket
- `web/` - Vue 前端

### 命令
```bash
# 依赖管理
uv sync

# 代码检查
uv run ruff check --fix . && uv run ruff format .
uv run mypy src/

# 测试
uv run pytest tests/ -v

# 启动开发
uv run uvicorn src.main:app --reload

# Docker
docker compose up -d
```

## 关键约束

### 代码规范
- Python 3.12+，所有函数需类型注解
- 使用现代语法: `list[]`, `dict[]`, `X | None`
- 异步优先 (async/await)

### 平台适配器
- 继承 `BaseAdapter`，实现 `fetch_positions()`
- 返回统一的 `PositionData` 结构
- 处理 API 限流和错误

### 测试
- 适配器测试需 mock HTTP 请求
- 数据库测试标记为集成测试
- 核心逻辑（detector）必须有单元测试

### 敏感信息
- `.env` 存储 API token，不提交到 git
- Telegram token 和 chat_id 通过环境变量配置
