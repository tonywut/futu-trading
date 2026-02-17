#!/usr/bin/env python3
"""
富途交易 Skill 测试脚本
"""

import json
import sys
import os

# 添加路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.openclaw_agent import FutuTradingAgent


def test_all():
    """测试所有功能"""
    
    print("="*60)
    print("富途交易 Skill 功能测试")
    print("="*60)
    
    # 创建 Agent
    print("\n[1] 创建交易 Agent...")
    agent = FutuTradingAgent(
        host="127.0.0.1",
        port=11111,
        trd_env="SIMULATE"
    )
    print("✅ Agent 创建成功")
    
    # 连接
    print("\n[2] 连接 OpenD...")
    result = agent.connect()
    print(f"连接结果：{'✅ 成功' if result['success'] else '❌ 失败'}")
    print(f"消息：{result.get('message', '')}")
    
    if not result['success']:
        print("\n⚠️  提示：请确保 OpenD 已启动并登录")
        print("   OpenD 下载地址：https://www.futunn.com/OpenAPI")
        return
    
    # 查询账户列表
    print("\n[3] 查询账户列表...")
    result = agent.handle_message('{"action": "get_acc_list"}')
    print(f"结果：{'✅ 成功' if result['success'] else '❌ 失败'}")
    if result['success'] and result.get('data'):
        print(f"账户数量：{len(result['data'])}")
    
    # 查询资金
    print("\n[4] 查询资金...")
    result = agent.handle_message('{"action": "get_funds"}')
    print(f"结果：{'✅ 成功' if result['success'] else '❌ 失败'}")
    if result['success'] and result.get('data'):
        data = result['data']
        if isinstance(data, dict):
            print(f"现金：{data.get('cash', 'N/A')}")
            print(f"市值：{data.get('market_val', 'N/A')}")
            print(f"总资产：{data.get('total_assets', 'N/A')}")
    
    # 查询持仓
    print("\n[5] 查询持仓...")
    result = agent.handle_message('{"action": "get_positions"}')
    print(f"结果：{'✅ 成功' if result['success'] else '❌ 失败'}")
    if result['success'] and result.get('data'):
        positions = result['data']
        print(f"持仓数量：{len(positions)}")
        for pos in positions[:3]:  # 显示前 3 条
            if isinstance(pos, dict):
                print(f"  - {pos.get('code', 'N/A')}: {pos.get('qty', 'N/A')} 股")
    
    # 查询订单
    print("\n[6] 查询今日订单...")
    result = agent.handle_message('{"action": "get_orders", "status": "TODAY"}')
    print(f"结果：{'✅ 成功' if result['success'] else '❌ 失败'}")
    if result['success'] and result.get('data'):
        orders = result['data']
        print(f"订单数量：{len(orders)}")
    
    # 订阅行情
    print("\n[7] 订阅行情 (HK.00700, US.AAPL)...")
    result = agent.handle_message('{"action": "subscribe_quote", "codes": ["HK.00700", "US.AAPL"]}')
    print(f"结果：{'✅ 成功' if result['success'] else '❌ 失败'}")
    
    # 获取快照
    print("\n[8] 获取行情快照...")
    result = agent.handle_message('{"action": "get_snapshot", "codes": ["HK.00700"]}')
    print(f"结果：{'✅ 成功' if result['success'] else '❌ 失败'}")
    if result['success'] and result.get('data'):
        data = result['data']
        if isinstance(data, list) and len(data) > 0:
            snapshot = data[0]
            print(f"代码：{snapshot.get('code', 'N/A')}")
            print(f"最新价：{snapshot.get('last_price', 'N/A')}")
            print(f"涨跌幅：{snapshot.get('price_change_rate', 'N/A')}%")
    
    # 获取 K 线
    print("\n[9] 获取 K 线数据 (US.AAPL, 日线, 5 条)...")
    result = agent.handle_message('{"action": "get_kline", "code": "US.AAPL", "kl_type": "DAY", "count": 5}')
    print(f"结果：{'✅ 成功' if result['success'] else '❌ 失败'}")
    if result['success'] and result.get('data'):
        klines = result['data']
        print(f"K 线数量：{len(klines)}")
        for kl in klines[:3]:
            if isinstance(kl, dict):
                print(f"  - {kl.get('time_key', 'N/A')}: 开={kl.get('open', 'N/A')} 收={kl.get('close', 'N/A')}")
    
    # 断开连接
    print("\n[10] 断开连接...")
    agent.disconnect()
    print("✅ 已断开连接")
    
    print("\n" + "="*60)
    print("测试完成!")
    print("="*60)


if __name__ == '__main__':
    test_all()
