#!/usr/bin/env python3
"""
富途交易 OpenClaw 集成模块
接收 OpenClaw 会话消息，执行交易指令
"""

import json
import logging
import sys
import os

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.trading_executor import TradingService, TradingResult
from scripts.connection import FutuConnection
from scripts.market_data import MarketData

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FutuTradingAgent:
    """
    富途交易 Agent
    接收 OpenClaw 消息指令，执行交易操作
    """
    
    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 11111,
        trd_env: str = "SIMULATE"
    ):
        """
        初始化交易 Agent
        
        Args:
            host: OpenD 地址
            port: OpenD 端口
            trd_env: 交易环境 SIMULATE 或 REAL
        """
        self.host = host
        self.port = port
        self.trd_env = trd_env
        
        self.trading_service = TradingService(host=host, port=port, trd_env=trd_env)
        self.connection = FutuConnection(host=host, port=port)
        self.market_data = None
        self._connected = False
    
    def connect(self) -> dict:
        """连接 OpenD"""
        # 连接交易
        trade_result = self.trading_service.connect()
        
        # 连接行情
        quote_result = self.connection.connect()
        if quote_result:
            self.market_data = MarketData(self.connection)
        
        self._connected = trade_result.success
        return trade_result.to_dict()
    
    def disconnect(self):
        """断开连接"""
        self.trading_service.disconnect()
        self.connection.disconnect()
        self._connected = False
    
    def handle_message(self, message: str) -> dict:
        """
        处理 OpenClaw 消息
        
        Args:
            message: JSON 格式的交易指令
            
        Returns:
            dict: 执行结果
        """
        try:
            # 解析消息
            if isinstance(message, str):
                cmd = json.loads(message)
            else:
                cmd = message
            
            action = cmd.get('action')
            
            if not action:
                return {
                    'success': False,
                    'action': 'unknown',
                    'message': '缺少 action 字段',
                    'error_code': 'MISSING_ACTION'
                }
            
            logger.info(f"收到交易指令：{action}")
            
            # 确保已连接
            if not self._connected:
                self.connect()
            
            # 路由到对应处理器
            handlers = {
                'place_order': self._handle_place_order,
                'cancel_order': self._handle_cancel_order,
                'modify_order': self._handle_modify_order,
                'get_positions': self._handle_get_positions,
                'get_funds': self._handle_get_funds,
                'get_orders': self._handle_get_orders,
                'get_acc_list': self._handle_get_acc_list,
                'connect': lambda: self.connect(),
                'disconnect': lambda: self._handle_disconnect(),
                'subscribe_quote': self._handle_subscribe_quote,
                'get_kline': self._handle_get_kline,
                'get_snapshot': self._handle_get_snapshot,
            }
            
            handler = handlers.get(action)
            if handler:
                return handler(cmd)
            else:
                return {
                    'success': False,
                    'action': action,
                    'message': f'不支持的操作：{action}',
                    'error_code': 'UNSUPPORTED_ACTION'
                }
                
        except json.JSONDecodeError as e:
            return {
                'success': False,
                'action': 'parse',
                'message': f'JSON 解析失败：{str(e)}',
                'error_code': 'JSON_ERROR'
            }
        except Exception as e:
            logger.exception(f"处理消息异常：{e}")
            return {
                'success': False,
                'action': 'unknown',
                'message': f'处理异常：{str(e)}',
                'error_code': 'EXCEPTION'
            }
    
    def _handle_place_order(self, cmd: dict) -> dict:
        """处理下单指令"""
        result = self.trading_service.place_order(
            code=cmd.get('code'),
            trd_side=cmd.get('trd_side'),
            qty=cmd.get('qty'),
            price=cmd.get('price'),
            order_type=cmd.get('order_type', 'NORMAL'),
            trd_env=cmd.get('trd_env'),
            stop_price=cmd.get('stop_price')
        )
        return result.to_dict()
    
    def _handle_cancel_order(self, cmd: dict) -> dict:
        """处理撤单指令"""
        result = self.trading_service.cancel_order(
            order_id=cmd.get('order_id'),
            trd_env=cmd.get('trd_env')
        )
        return result.to_dict()
    
    def _handle_modify_order(self, cmd: dict) -> dict:
        """处理改单指令"""
        result = self.trading_service.modify_order(
            order_id=cmd.get('order_id'),
            qty=cmd.get('qty'),
            price=cmd.get('price'),
            trd_env=cmd.get('trd_env')
        )
        return result.to_dict()
    
    def _handle_get_positions(self, cmd: dict) -> dict:
        """处理查询持仓指令"""
        result = self.trading_service.get_positions(
            trd_env=cmd.get('trd_env')
        )
        return result.to_dict()
    
    def _handle_get_funds(self, cmd: dict) -> dict:
        """处理查询资金指令"""
        result = self.trading_service.get_funds(
            trd_env=cmd.get('trd_env')
        )
        return result.to_dict()
    
    def _handle_get_orders(self, cmd: dict) -> dict:
        """处理查询订单指令"""
        result = self.trading_service.get_orders(
            status=cmd.get('status', 'TODAY'),
            trd_env=cmd.get('trd_env')
        )
        return result.to_dict()
    
    def _handle_get_acc_list(self, cmd: dict) -> dict:
        """处理查询账户列表指令"""
        result = self.trading_service.get_acc_list()
        return result.to_dict()
    
    def _handle_disconnect(self) -> dict:
        """处理断开连接指令"""
        self.disconnect()
        return {
            'success': True,
            'action': 'disconnect',
            'message': '已断开连接'
        }
    
    def _handle_subscribe_quote(self, cmd: dict) -> dict:
        """处理订阅行情指令"""
        if not self.market_data:
            return {
                'success': False,
                'action': 'subscribe_quote',
                'message': '行情连接未建立',
                'error_code': 'NOT_CONNECTED'
            }
        
        codes = cmd.get('codes', [])
        result = self.market_data.subscribe_quote(codes)
        
        return {
            'success': result[0] == 0,
            'action': 'subscribe_quote',
            'data': result[1] if result[0] == 0 else None,
            'message': '订阅成功' if result[0] == 0 else str(result[1])
        }
    
    def _handle_get_kline(self, cmd: dict) -> dict:
        """处理获取 K 线指令"""
        if not self.market_data:
            return {
                'success': False,
                'action': 'get_kline',
                'message': '行情连接未建立',
                'error_code': 'NOT_CONNECTED'
            }
        
        result = self.market_data.get_kline(
            code=cmd.get('code'),
            kl_type=cmd.get('kl_type', 'DAY'),
            count=cmd.get('count', 100),
            start=cmd.get('start'),
            end=cmd.get('end')
        )
        
        # DataFrame 转 JSON
        data = None
        if result[0] == 0 and hasattr(result[1], 'to_dict'):
            data = result[1].to_dict('records')
        
        return {
            'success': result[0] == 0,
            'action': 'get_kline',
            'data': data,
            'message': '获取成功' if result[0] == 0 else str(result[1])
        }
    
    def _handle_get_snapshot(self, cmd: dict) -> dict:
        """处理获取快照指令"""
        if not self.market_data:
            return {
                'success': False,
                'action': 'get_snapshot',
                'message': '行情连接未建立',
                'error_code': 'NOT_CONNECTED'
            }
        
        codes = cmd.get('codes', [])
        result = self.market_data.get_snapshot(codes)
        
        # DataFrame 转 JSON
        data = None
        if result[0] == 0 and hasattr(result[1], 'to_dict'):
            data = result[1].to_dict('records')
        
        return {
            'success': result[0] == 0,
            'action': 'get_snapshot',
            'data': data,
            'message': '获取成功' if result[0] == 0 else str(result[1])
        }


# 主函数 - 用于测试
if __name__ == '__main__':
    import sys
    
    agent = FutuTradingAgent(trd_env='SIMULATE')
    
    # 测试连接
    print("测试连接...")
    result = agent.connect()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    
    # 测试查询资金
    print("\n测试查询资金...")
    result = agent.handle_message('{"action": "get_funds"}')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    
    # 测试查询持仓
    print("\n测试查询持仓...")
    result = agent.handle_message('{"action": "get_positions"}')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    
    # 断开连接
    agent.disconnect()
