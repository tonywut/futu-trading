# 富途证券交易 Skill (futu-trading)

富途证券 OpenAPI 交易执行接口，为 OpenClaw 提供完整的行情和交易能力。

## 功能特性

✅ **行情数据**
- 实时行情订阅
- K 线数据获取（1 分钟/5 分钟/15 分钟/30 分钟/60 分钟/日/周/月）
- 实时市场快照
- 买卖十档盘口

✅ **交易执行**
- 下单（限价/市价/止损/止损限价）
- 撤单
- 改单
- 订单查询

✅ **账户管理**
- 持仓查询
- 资金查询
- 账户列表
- 订单历史

✅ **多市场支持**
- 港股 (HK.XXXXX)
- 美股 (US.XXXXX)
- A 股通 (SH.XXXXX / SZ.XXXXX)
- 期货

✅ **双环境**
- SIMULATE: 模拟交易（测试用）
- REAL: 真实交易（⚠️ 涉及真实资金）

## 快速开始

### 1. 安装 OpenD

下载并启动 OpenD 网关：https://www.futunn.com/OpenAPI

### 2. 安装依赖

```bash
pip install futu-api
```

### 3. 使用示例

```python
from scripts.openclaw_agent import FutuTradingAgent

# 创建 Agent
agent = FutuTradingAgent(host="127.0.0.1", port=11111, trd_env="SIMULATE")
agent.connect()

# 查询资金
result = agent.handle_message('{"action": "get_funds"}')
print(result)

# 下单买入
result = agent.handle_message('''
{
  "action": "place_order",
  "code": "HK.00700",
  "trd_side": "BUY",
  "qty": 100,
  "price": 350.0,
  "trd_env": "SIMULATE"
}
''')
print(result)

# 查询持仓
result = agent.handle_message('{"action": "get_positions"}')
print(result)

agent.disconnect()
```

## 模块结构

```
futu-trading/
├── SKILL.md              # 技能文档
├── README.md             # 本文件
├── cli.py                # 命令行接口
└── scripts/
    ├── __init__.py       # 包导出
    ├── connection.py     # OpenD 连接管理
    ├── market_data.py    # 行情数据模块
    ├── trading_executor.py  # 交易执行核心
    └── openclaw_agent.py # OpenClaw 集成
```

## 指令格式

所有指令通过 JSON 消息发送：

```json
{
  "action": "操作名称",
  "参数 1": "值 1",
  "参数 2": "值 2"
}
```

### 支持的操作

| 操作 | 说明 |
|-----|------|
| `place_order` | 下单 |
| `cancel_order` | 撤单 |
| `modify_order` | 改单 |
| `get_positions` | 查询持仓 |
| `get_funds` | 查询资金 |
| `get_orders` | 查询订单 |
| `get_acc_list` | 查询账户列表 |
| `subscribe_quote` | 订阅行情 |
| `get_kline` | 获取 K 线 |
| `get_snapshot` | 获取快照 |
| `connect` | 连接 OpenD |
| `disconnect` | 断开连接 |

详细参数见 [SKILL.md](./SKILL.md)

## 安全提醒

⚠️ **重要：**

1. 先在 `SIMULATE` 模拟环境充分测试
2. 确认 OpenD 连接和登录状态正常
3. 了解订单类型在不同市场的规则
4. 本 skill 只负责执行指令，不做决策判断
5. 调用方负责风控策略

## 错误处理

所有操作返回统一格式：

```json
{
  "success": true/false,
  "action": "操作名称",
  "data": {...},
  "message": "描述信息",
  "error_code": "错误码（失败时）"
}
```

## 更多信息

- 富途 OpenAPI 文档：https://openapi.futunn.com/futu-api-doc/
- 详细使用说明：[SKILL.md](./SKILL.md)
