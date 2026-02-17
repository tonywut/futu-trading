# 富途交易执行接口 (Futu Trading Interface)

**被动交易服务** - 不自主决策交易，只接收并执行外部发送的交易指令。

## 架构

```
┌──────────────────┐
│   调用来源        │
│ OpenClaw/其他 skill│
└────────┬─────────┘
         │ JSON 指令
         ▼
┌──────────────────┐     ┌──────────────┐
│  openclaw_agent  │────▶│   OpenD      │
│  (消息路由)      │     │   Gateway    │
└────────┬─────────┘     └──────────────┘
         │                      │
         ▼                      ▼
┌──────────────────┐     ┌──────────────┐
│trading_executor  │     │   富途服务器 │
│  (交易执行)      │     └──────────────┘
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│   返回执行结果   │
└──────────────────┘
```

**模块分工：**
- **connection.py**: OpenD 连接管理
- **market_data.py**: 行情数据获取（订阅/K 线/快照）
- **trading_executor.py**: 交易执行核心（下单/撤单/持仓/资金）
- **openclaw_agent.py**: OpenClaw 消息路由和指令处理

---

## 前置准备

### 1. 安装 OpenD 网关

OpenD 是连接富途服务器的网关程序，必须安装。

**下载（选择对应系统）：**

| 系统 | 下载 |
|-----|------|
| Windows | [下载](https://www.futunn.com/download/fetch-lasted-link?name=opend-windows) |
| MacOS | [下载](https://www.futunn.com/download/fetch-lasted-link?name=opend-macos) |
| CentOS | [下载](https://www.futunn.com/download/fetch-lasted-link?name=opend-centos) |
| Ubuntu | [下载](https://www.futunn.com/download/fetch-lasted-link?name=opend-ubuntu) |

**启动：**

```bash
# Windows: 解压后双击 OpenD.exe

# MacOS
./OpenD.app/Contents/MacOS/OpenD

# Linux
tar -xzf OpenD.tar.gz && ./OpenD
```

**配置：**
- 监听地址：`127.0.0.1`（默认）
- 监听端口：`11111`（默认）
- 输入富途牛牛号登录

### 2. 安装 Futu Python SDK

```bash
pip install futu-api

# 验证
python3 -c "from futu import OpenQuoteContext; print('OK')"
```

---

## 使用方式

### 方式 1：OpenClaw 会话消息调用

通过 `sessions_send` 发送交易指令：

```python
from sessions_send import sessions_send

# 下单买入
sessions_send(
    sessionKey="futu-trading",
    message='{"action": "place_order", "code": "HK.00700", "trd_side": "BUY", "qty": 100, "price": 350.0, "trd_env": "SIMULATE"}'
)

# 查询持仓
sessions_send(
    sessionKey="futu-trading",
    message='{"action": "get_positions", "trd_env": "SIMULATE"}'
)

# 查询资金
sessions_send(
    sessionKey="futu-trading",
    message='{"action": "get_funds", "trd_env": "SIMULATE"}'
)

# 撤单
sessions_send(
    sessionKey="futu-trading",
    message='{"action": "cancel_order", "order_id": 123456789, "trd_env": "SIMULATE"}'
)

# 订阅行情
sessions_send(
    sessionKey="futu-trading",
    message='{"action": "subscribe_quote", "codes": ["HK.00700", "US.AAPL"]}'
)

# 获取 K 线
sessions_send(
    sessionKey="futu-trading",
    message='{"action": "get_kline", "code": "US.AAPL", "kl_type": "DAY", "count": 30}'
)
```

### 方式 2：导入模块直接调用

```python
from scripts.trading_executor import TradingService
from scripts.openclaw_agent import FutuTradingAgent

# 使用交易服务
service = TradingService(host="127.0.0.1", port=11111, trd_env="SIMULATE")
service.connect()

# 下单
result = service.place_order(
    code="HK.00700",
    trd_side="BUY",
    qty=100,
    price=350.0
)
print(result.to_dict())

# 查询持仓
positions = service.get_positions()

# 查询资金
funds = service.get_funds()

# 撤单
service.cancel_order(order_id=123456789)

# 使用 Agent（支持行情 + 交易）
agent = FutuTradingAgent(host="127.0.0.1", port=11111)
agent.connect()

# 通过消息处理
result = agent.handle_message('{"action": "get_funds"}')
print(result)

agent.disconnect()
```

### 方式 3：命令行执行

```bash
cd skills/futu-trading

# 下单买入
python3 cli.py place-order \
    --code HK.00700 \
    --side BUY \
    --qty 100 \
    --price 350.0 \
    --env SIMULATE

# 查询持仓
python3 cli.py get-positions --env SIMULATE

# 查询资金
python3 cli.py get-funds --env SIMULATE

# 查询订单
python3 cli.py get-orders --env SIMULATE

# 撤单
python3 cli.py cancel-order --order-id 123456789 --env SIMULATE

# JSON 输出
python3 cli.py get-funds --env SIMULATE --json
```

---

## 交易指令格式

### 下单 (place_order)

```json
{
  "action": "place_order",
  "code": "HK.00700",
  "trd_side": "BUY",
  "order_type": "NORMAL",
  "qty": 100,
  "price": 350.0,
  "trd_env": "SIMULATE"
}
```

**参数说明：**

| 字段 | 必填 | 说明 |
|-----|------|------|
| action | 是 | `place_order` |
| code | 是 | 股票代码，如 HK.00700、US.AAPL |
| trd_side | 是 | BUY(买入) / SELL(卖出) |
| order_type | 否 | NORMAL(限价，默认) / MARKET(市价) / STOP(止损) / STOP_LIMIT(止损限价) |
| qty | 是 | 数量 (港股/美股整数) |
| price | 条件 | 限价单必填，市价单可选 |
| stop_price | 条件 | 止损单必填 |
| trd_env | 是 | SIMULATE(模拟) / REAL(实盘) |

### 撤单 (cancel_order)

```json
{
  "action": "cancel_order",
  "order_id": 123456789,
  "trd_env": "SIMULATE"
}
```

### 改单 (modify_order)

```json
{
  "action": "modify_order",
  "order_id": 123456789,
  "qty": 200,
  "price": 355.0,
  "trd_env": "SIMULATE"
}
```

### 查询持仓 (get_positions)

```json
{
  "action": "get_positions",
  "trd_env": "SIMULATE"
}
```

### 查询资金 (get_funds)

```json
{
  "action": "get_funds",
  "trd_env": "SIMULATE"
}
```

### 查询订单 (get_orders)

```json
{
  "action": "get_orders",
  "status": "TODAY",
  "trd_env": "SIMULATE"
}
```

### 查询账户列表 (get_acc_list)

```json
{
  "action": "get_acc_list"
}
```

### 订阅行情 (subscribe_quote)

```json
{
  "action": "subscribe_quote",
  "codes": ["HK.00700", "US.AAPL"]
}
```

### 获取 K 线 (get_kline)

```json
{
  "action": "get_kline",
  "code": "US.AAPL",
  "kl_type": "DAY",
  "count": 100,
  "start": "2024-01-01",
  "end": "2024-12-31"
}
```

**kl_type 可选值：** `1M`, `5M`, `15M`, `30M`, `60M`, `DAY`, `WEEK`, `MONTH`

### 获取快照 (get_snapshot)

```json
{
  "action": "get_snapshot",
  "codes": ["HK.00700", "US.AAPL"]
}
```

---

## 返回结果格式

```json
{
  "success": true,
  "action": "place_order",
  "data": {
    "order_id": 123456789,
    "order_id_ex": "FT123456789",
    "status": "SUBMITTED",
    "code": "HK.00700",
    "trd_side": "BUY",
    "qty": 100,
    "price": 350.0
  },
  "message": "下单成功，订单 ID: 123456789"
}
```

**失败响应：**

```json
{
  "success": false,
  "action": "place_order",
  "error_code": "ORDER_FAILED",
  "message": "下单失败：资金不足",
  "data": null
}
```

---

## 支持的市场和品种

| 市场 | 代码示例 | 模拟交易 | 真实交易 |
|------|---------|----------|----------|
| 港股 | HK.00700 | ✅ | ✅ |
| 美股 | US.AAPL | ✅ | ✅ |
| A 股通 | SH.600519 / SZ.000001 | ✅ | ✅ |
| 期货 | 详见期货代码 | ✅ | ✅ |

**trd_env 参数：**
- `SIMULATE`: 模拟账户（测试用，无真实资金风险）
- `REAL`: 真实账户（⚠️ 涉及真实资金）

---

## 订单类型

| 类型 | 说明 | 使用场景 |
|-----|------|---------|
| NORMAL | 限价单 | 指定价格交易 |
| MARKET | 市价单 | 立即成交 |
| STOP | 止损市价单 | 到达触发价后以市价下单 |
| STOP_LIMIT | 止损限价单 | 到达触发价后以限价下单 |

---

## 错误处理

常见错误码：

| 错误码 | 说明 |
|-------|------|
| NOT_CONNECTED | 未连接到 OpenD |
| INVALID_SIDE | 无效的交易方向 |
| INVALID_ORDER_TYPE | 无效的订单类型 |
| MISSING_PRICE | 限价单缺少价格 |
| MISSING_STOP_PRICE | 止损单缺少止损价 |
| ORDER_FAILED | 下单失败（资金不足/持仓不足等） |
| CANCEL_FAILED | 撤单失败 |
| QUERY_FAILED | 查询失败 |
| JSON_ERROR | JSON 解析失败 |
| UNSUPPORTED_ACTION | 不支持的操作 |

---

## 安全提醒

⚠️ **实盘交易前务必：**

1. 先在 `SIMULATE` 模拟环境充分测试
2. 确认 OpenD 连接和登录状态
3. 了解订单类型在不同市场的规则
4. 设置好风控参数（由调用方控制）

**本 skill 执行指令不做决策判断，调用方负责风控策略。**

---

## 示例场景

### 场景 1：查询账户状态

```python
# 查询资金
agent.handle_message('{"action": "get_funds", "trd_env": "SIMULATE"}')

# 查询持仓
agent.handle_message('{"action": "get_positions", "trd_env": "SIMULATE"}')
```

### 场景 2：买入股票

```python
# 限价买入 100 股腾讯
agent.handle_message('''
{
  "action": "place_order",
  "code": "HK.00700",
  "trd_side": "BUY",
  "order_type": "NORMAL",
  "qty": 100,
  "price": 350.0,
  "trd_env": "SIMULATE"
}
''')
```

### 场景 3：市价卖出

```python
# 市价卖出 100 股腾讯
agent.handle_message('''
{
  "action": "place_order",
  "code": "HK.00700",
  "trd_side": "SELL",
  "order_type": "MARKET",
  "qty": 100,
  "trd_env": "SIMULATE"
}
''')
```

### 场景 4：查询并撤单

```python
# 查询今日订单
result = agent.handle_message('{"action": "get_orders", "status": "TODAY"}')

# 撤单
order_id = result['data'][0]['order_id']
agent.handle_message(f'{{"action": "cancel_order", "order_id": {order_id}}}')
```

### 场景 5：获取行情数据

```python
# 订阅实时行情
agent.handle_message('{"action": "subscribe_quote", "codes": ["HK.00700", "US.AAPL"]}')

# 获取 K 线
agent.handle_message('''
{
  "action": "get_kline",
  "code": "US.AAPL",
  "kl_type": "DAY",
  "count": 30
}
''')

# 获取实时快照
agent.handle_message('{"action": "get_snapshot", "codes": ["HK.00700"]}')
```
