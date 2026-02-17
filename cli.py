#!/usr/bin/env python3
"""
富途交易 CLI 命令行接口
支持通过命令行执行交易操作
"""

import argparse
import json
import sys
import logging
from scripts.trading_executor import TradingService, TradingResult

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description='富途交易 CLI')
    parser.add_argument('--host', default='127.0.0.1', help='OpenD 地址')
    parser.add_argument('--port', type=int, default=11111, help='OpenD 端口')
    parser.add_argument('--env', choices=['SIMULATE', 'REAL'], default='SIMULATE', help='交易环境')
    parser.add_argument('--json', action='store_true', help='以 JSON 格式输出')
    
    subparsers = parser.add_subparsers(dest='command', help='命令')
    
    # 连接测试
    subparsers.add_parser('connect', help='测试连接')
    
    # 下单
    place_parser = subparsers.add_parser('place-order', help='下单')
    place_parser.add_argument('--code', required=True, help='股票代码')
    place_parser.add_argument('--side', required=True, choices=['BUY', 'SELL'], help='买卖方向')
    place_parser.add_argument('--qty', type=float, required=True, help='数量')
    place_parser.add_argument('--price', type=float, help='价格（限价单）')
    place_parser.add_argument('--type', choices=['NORMAL', 'MARKET', 'STOP', 'STOP_LIMIT'], default='NORMAL', help='订单类型')
    place_parser.add_argument('--stop-price', type=float, help='止损价（止损单）')
    
    # 撤单
    cancel_parser = subparsers.add_parser('cancel-order', help='撤单')
    cancel_parser.add_argument('--order-id', type=int, required=True, help='订单 ID')
    
    # 改单
    modify_parser = subparsers.add_parser('modify-order', help='改单')
    modify_parser.add_argument('--order-id', type=int, required=True, help='订单 ID')
    modify_parser.add_argument('--qty', type=float, help='新数量')
    modify_parser.add_argument('--price', type=float, help='新价格')
    
    # 查询持仓
    subparsers.add_parser('get-positions', help='查询持仓')
    
    # 查询资金
    subparsers.add_parser('get-funds', help='查询资金')
    
    # 查询订单
    orders_parser = subparsers.add_parser('get-orders', help='查询订单')
    orders_parser.add_argument('--status', choices=['TODAY', 'HISTORY'], default='TODAY', help='订单状态')
    
    # 账户列表
    subparsers.add_parser('get-acc-list', help='查询账户列表')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # 创建服务
    service = TradingService(
        host=args.host,
        port=args.port,
        trd_env=args.env
    )
    
    # 连接
    if args.command != 'connect':
        result = service.connect()
        if not result.success:
            print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2) if args.json else f"连接失败：{result.message}")
            sys.exit(1)
    
    try:
        # 执行命令
        result = None
        
        if args.command == 'connect':
            result = service.connect()
        
        elif args.command == 'place-order':
            result = service.place_order(
                code=args.code,
                trd_side=args.side,
                qty=args.qty,
                price=args.price,
                order_type=args.type,
                stop_price=args.stop_price
            )
        
        elif args.command == 'cancel-order':
            result = service.cancel_order(order_id=args.order_id)
        
        elif args.command == 'modify-order':
            result = service.modify_order(
                order_id=args.order_id,
                qty=args.qty,
                price=args.price
            )
        
        elif args.command == 'get-positions':
            result = service.get_positions()
        
        elif args.command == 'get-funds':
            result = service.get_funds()
        
        elif args.command == 'get-orders':
            result = service.get_orders(status=args.status)
        
        elif args.command == 'get-acc-list':
            result = service.get_acc_list()
        
        # 输出结果
        if result:
            if args.json:
                print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2, default=str))
            else:
                print(f"\n{'='*50}")
                print(f"操作：{result.action}")
                print(f"状态：{'✅ 成功' if result.success else '❌ 失败'}")
                print(f"消息：{result.message}")
                if result.data:
                    print(f"\n数据:")
                    if isinstance(result.data, list):
                        for item in result.data[:10]:  # 只显示前 10 条
                            print(f"  - {item}")
                        if len(result.data) > 10:
                            print(f"  ... 共 {len(result.data)} 条")
                    else:
                        print(f"  {result.data}")
                print(f"{'='*50}\n")
    
    finally:
        service.disconnect()


if __name__ == '__main__':
    main()
