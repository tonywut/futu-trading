#!/usr/bin/env python3
"""
富途交易执行核心模块
提供下单、撤单、改单、查询持仓、查询资金、查询订单等功能
"""

import logging
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from enum import Enum
from futu import (
    OpenSecTradeContext,  # 证券交易上下文（通用）
    OpenHKTradeContext,   # 港股交易
    OpenUSTradeContext,   # 美股交易
    OpenCNTradeContext,   # A 股交易
    TrdSide,
    OrderType,
    TrdEnv,
    RET_OK,
    RET_ERROR,
    OrderStatus,
    KLType,
    SubType
)

logger = logging.getLogger(__name__)


class TrdEnvStr(str, Enum):
    """交易环境枚举"""
    SIMULATE = "SIMULATE"
    REAL = "REAL"


class TrdSideStr(str, Enum):
    """交易方向枚举"""
    BUY = "BUY"
    SELL = "SELL"


class OrderTypeStr(str, Enum):
    """订单类型枚举"""
    NORMAL = "NORMAL"      # 限价单
    MARKET = "MARKET"      # 市价单
    STOP = "STOP"          # 止损市价单
    STOP_LIMIT = "STOP_LIMIT"  # 止损限价单


@dataclass
class TradingResult:
    """交易结果"""
    success: bool
    action: str
    data: Optional[Any] = None
    message: str = ""
    error_code: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "success": self.success,
            "action": self.action,
            "data": self.data,
            "message": self.message,
            "error_code": self.error_code
        }


class TradingService:
    """
    富途交易服务类
    提供完整的交易执行功能
    """
    
    # 交易方向映射
    SIDE_MAP = {
        "BUY": TrdSide.BUY,
        "SELL": TrdSide.SELL
    }
    
    # 订单类型映射
    ORDER_TYPE_MAP = {
        "NORMAL": OrderType.NORMAL,
        "MARKET": OrderType.MARKET,
        "STOP": OrderType.STOP,
        "STOP_LIMIT": OrderType.STOP_LIMIT
    }
    
    # 交易环境映射
    TRD_ENV_MAP = {
        "SIMULATE": TrdEnv.SIMULATE,
        "REAL": TrdEnv.REAL
    }
    
    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 11111,
        is_encrypt: bool = False,
        trd_env: str = "SIMULATE"
    ):
        """
        初始化交易服务
        
        Args:
            host: OpenD 服务器地址
            port: OpenD 服务器端口
            is_encrypt: 是否启用加密
            trd_env: 交易环境 SIMULATE 或 REAL
        """
        self.host = host
        self.port = port
        self.is_encrypt = is_encrypt
        self.trd_env = self.TRD_ENV_MAP.get(trd_env, TrdEnv.SIMULATE)
        
        self._trade_ctx: Optional[OpenSecTradeContext] = None
        self._connected = False
        self._last_error: Optional[str] = None
        
        # 解锁密码（如果需要）
        self._unlock_password = None
        
    def connect(self, unlock_password: Optional[str] = None) -> TradingResult:
        """
        连接到 OpenD 交易网关
        
        Args:
            unlock_password: 解锁密码（如果需要解锁交易账户）
            
        Returns:
            TradingResult: 连接结果
        """
        try:
            logger.info(f"正在连接交易 OpenD: {self.host}:{self.port}")
            
            self._trade_ctx = OpenSecTradeContext(
                host=self.host,
                port=self.port,
                is_encrypt=self.is_encrypt
            )
            
            # 如果需要解锁密码，设置解锁密码
            if unlock_password:
                self._unlock_password = unlock_password
                ret, data = self._trade_ctx.unlock_trade(password=unlock_password)
                if ret != RET_OK:
                    logger.warning(f"解锁交易账户失败：{data}")
            
            self._connected = True
            self._last_error = None
            logger.info("交易 OpenD 连接成功")
            
            return TradingResult(
                success=True,
                action="connect",
                message="连接成功"
            )
            
        except Exception as e:
            self._last_error = str(e)
            logger.error(f"交易 OpenD 连接失败：{e}")
            return TradingResult(
                success=False,
                action="connect",
                error_code="CONNECT_ERROR",
                message=f"连接失败：{str(e)}"
            )
    
    def disconnect(self) -> None:
        """断开连接"""
        try:
            if self._trade_ctx:
                self._trade_ctx.close()
                self._trade_ctx = None
            self._connected = False
            logger.info("交易 OpenD 连接已断开")
        except Exception as e:
            logger.error(f"断开连接时出错：{e}")
    
    def is_connected(self) -> bool:
        """检查连接状态"""
        return self._connected and self._trade_ctx is not None
    
    def _ensure_connected(self) -> TradingResult:
        """确保已连接"""
        if not self.is_connected():
            return TradingResult(
                success=False,
                action="_ensure_connected",
                error_code="NOT_CONNECTED",
                message="未连接到 OpenD，请先调用 connect()"
            )
        return TradingResult(success=True, action="_ensure_connected")
    
    def place_order(
        self,
        code: str,
        trd_side: str,
        qty: float,
        price: Optional[float] = None,
        order_type: str = "NORMAL",
        trd_env: Optional[str] = None,
        **kwargs
    ) -> TradingResult:
        """
        下单
        
        Args:
            code: 股票代码，如 HK.00700, US.AAPL
            trd_side: 交易方向 BUY 或 SELL
            qty: 数量
            price: 价格（限价单必填，市价单可选）
            order_type: 订单类型 NORMAL/MARKET/STOP/STOP_LIMIT
            trd_env: 交易环境 SIMULATE 或 REAL（可选，覆盖构造函数设置）
            **kwargs: 其他参数（如 stop_price 止损价等）
            
        Returns:
            TradingResult: 下单结果
        """
        # 检查连接
        conn_check = self._ensure_connected()
        if not conn_check.success:
            return conn_check
        
        try:
            # 参数转换
            side = self.SIDE_MAP.get(trd_side.upper())
            if side is None:
                return TradingResult(
                    success=False,
                    action="place_order",
                    error_code="INVALID_SIDE",
                    message=f"无效的交易方向：{trd_side}"
                )
            
            order_type_enum = self.ORDER_TYPE_MAP.get(order_type.upper())
            if order_type_enum is None:
                return TradingResult(
                    success=False,
                    action="place_order",
                    error_code="INVALID_ORDER_TYPE",
                    message=f"无效的订单类型：{order_type}"
                )
            
            env = self.TRD_ENV_MAP.get(trd_env, self.trd_env) if trd_env else self.trd_env
            
            # 构建下单参数
            order_args = {
                'code': code,
                'trd_side': side,
                'order_type': order_type_enum,
                'qty': qty,
                'trd_env': env
            }
            
            # 限价单需要价格
            if order_type.upper() in ["NORMAL", "STOP_LIMIT"]:
                if price is None:
                    return TradingResult(
                        success=False,
                        action="place_order",
                        error_code="MISSING_PRICE",
                        message="限价单必须指定价格"
                    )
                order_args['price'] = price
            
            # 止损单需要止损价
            if order_type.upper() in ["STOP", "STOP_LIMIT"]:
                stop_price = kwargs.get('stop_price')
                if stop_price is None:
                    return TradingResult(
                        success=False,
                        action="place_order",
                        error_code="MISSING_STOP_PRICE",
                        message="止损单必须指定止损价"
                    )
                order_args['stop_price'] = stop_price
            
            # 执行下单
            ret, data = self._trade_ctx.place_order(**order_args)
            
            if ret == RET_OK:
                order_id = data.get('order_id', None) if isinstance(data, dict) else None
                logger.info(f"下单成功：{code} {trd_side} {qty} @ {price}, 订单 ID: {order_id}")
                return TradingResult(
                    success=True,
                    action="place_order",
                    data=data,
                    message=f"下单成功，订单 ID: {order_id}"
                )
            else:
                logger.error(f"下单失败：{data}")
                return TradingResult(
                    success=False,
                    action="place_order",
                    error_code="ORDER_FAILED",
                    message=f"下单失败：{data}"
                )
                
        except Exception as e:
            logger.error(f"下单异常：{e}")
            return TradingResult(
                success=False,
                action="place_order",
                error_code="EXCEPTION",
                message=f"下单异常：{str(e)}"
            )
    
    def cancel_order(
        self,
        order_id: int,
        trd_env: Optional[str] = None
    ) -> TradingResult:
        """
        撤单
        
        Args:
            order_id: 订单 ID
            trd_env: 交易环境（可选）
            
        Returns:
            TradingResult: 撤单结果
        """
        conn_check = self._ensure_connected()
        if not conn_check.success:
            return conn_check
        
        try:
            env = self.TRD_ENV_MAP.get(trd_env, self.trd_env) if trd_env else self.trd_env
            
            ret, data = self._trade_ctx.cancel_order(
                order_id=order_id,
                trd_env=env
            )
            
            if ret == RET_OK:
                logger.info(f"撤单成功：订单 ID {order_id}")
                return TradingResult(
                    success=True,
                    action="cancel_order",
                    data=data,
                    message=f"撤单成功"
                )
            else:
                logger.error(f"撤单失败：{data}")
                return TradingResult(
                    success=False,
                    action="cancel_order",
                    error_code="CANCEL_FAILED",
                    message=f"撤单失败：{data}"
                )
                
        except Exception as e:
            logger.error(f"撤单异常：{e}")
            return TradingResult(
                success=False,
                action="cancel_order",
                error_code="EXCEPTION",
                message=f"撤单异常：{str(e)}"
            )
    
    def modify_order(
        self,
        order_id: int,
        qty: Optional[float] = None,
        price: Optional[float] = None,
        trd_env: Optional[str] = None
    ) -> TradingResult:
        """
        改单
        
        Args:
            order_id: 订单 ID
            qty: 新数量（可选）
            price: 新价格（可选）
            trd_env: 交易环境（可选）
            
        Returns:
            TradingResult: 改单结果
        """
        conn_check = self._ensure_connected()
        if not conn_check.success:
            return conn_check
        
        try:
            env = self.TRD_ENV_MAP.get(trd_env, self.trd_env) if trd_env else self.trd_env
            
            ret, data = self._trade_ctx.modify_order(
                order_id=order_id,
                qty=qty,
                price=price,
                trd_env=env
            )
            
            if ret == RET_OK:
                logger.info(f"改单成功：订单 ID {order_id}")
                return TradingResult(
                    success=True,
                    action="modify_order",
                    data=data,
                    message="改单成功"
                )
            else:
                logger.error(f"改单失败：{data}")
                return TradingResult(
                    success=False,
                    action="modify_order",
                    error_code="MODIFY_FAILED",
                    message=f"改单失败：{data}"
                )
                
        except Exception as e:
            logger.error(f"改单异常：{e}")
            return TradingResult(
                success=False,
                action="modify_order",
                error_code="EXCEPTION",
                message=f"改单异常：{str(e)}"
            )
    
    def get_positions(
        self,
        trd_env: Optional[str] = None
    ) -> TradingResult:
        """
        查询持仓
        
        Args:
            trd_env: 交易环境（可选）
            
        Returns:
            TradingResult: 持仓列表
        """
        conn_check = self._ensure_connected()
        if not conn_check.success:
            return conn_check
        
        try:
            env = self.TRD_ENV_MAP.get(trd_env, self.trd_env) if trd_env else self.trd_env
            
            ret, data = self._trade_ctx.position_list_query(trd_env=env)
            
            if ret == RET_OK:
                positions = data if isinstance(data, list) else []
                logger.info(f"查询持仓成功，共 {len(positions)} 条记录")
                return TradingResult(
                    success=True,
                    action="get_positions",
                    data=positions,
                    message=f"查询成功，共 {len(positions)} 条持仓"
                )
            else:
                logger.error(f"查询持仓失败：{data}")
                return TradingResult(
                    success=False,
                    action="get_positions",
                    error_code="QUERY_FAILED",
                    message=f"查询持仓失败：{data}"
                )
                
        except Exception as e:
            logger.error(f"查询持仓异常：{e}")
            return TradingResult(
                success=False,
                action="get_positions",
                error_code="EXCEPTION",
                message=f"查询持仓异常：{str(e)}"
            )
    
    def get_funds(
        self,
        trd_env: Optional[str] = None
    ) -> TradingResult:
        """
        查询资金
        
        Args:
            trd_env: 交易环境（可选）
            
        Returns:
            TradingResult: 资金信息
        """
        conn_check = self._ensure_connected()
        if not conn_check.success:
            return conn_check
        
        try:
            env = self.TRD_ENV_MAP.get(trd_env, self.trd_env) if trd_env else self.trd_env
            
            ret, data = self._trade_ctx.accinfo_query(trd_env=env)
            
            if ret == RET_OK:
                funds = data[0] if isinstance(data, list) and len(data) > 0 else data
                logger.info(f"查询资金成功")
                return TradingResult(
                    success=True,
                    action="get_funds",
                    data=funds,
                    message="查询资金成功"
                )
            else:
                logger.error(f"查询资金失败：{data}")
                return TradingResult(
                    success=False,
                    action="get_funds",
                    error_code="QUERY_FAILED",
                    message=f"查询资金失败：{data}"
                )
                
        except Exception as e:
            logger.error(f"查询资金异常：{e}")
            return TradingResult(
                success=False,
                action="get_funds",
                error_code="EXCEPTION",
                message=f"查询资金异常：{str(e)}"
            )
    
    def get_orders(
        self,
        status: str = "TODAY",
        trd_env: Optional[str] = None
    ) -> TradingResult:
        """
        查询订单
        
        Args:
            status: 订单状态过滤 TODAY(今日) / HISTORY(历史)
            trd_env: 交易环境（可选）
            
        Returns:
            TradingResult: 订单列表
        """
        conn_check = self._ensure_connected()
        if not conn_check.success:
            return conn_check
        
        try:
            env = self.TRD_ENV_MAP.get(trd_env, self.trd_env) if trd_env else self.trd_env
            
            # 查询今日订单
            ret, data = self._trade_ctx.order_list_query(
                trd_env=env
            )
            
            if ret == RET_OK:
                orders = data if isinstance(data, list) else []
                logger.info(f"查询订单成功，共 {len(orders)} 条记录")
                return TradingResult(
                    success=True,
                    action="get_orders",
                    data=orders,
                    message=f"查询成功，共 {len(orders)} 条订单"
                )
            else:
                logger.error(f"查询订单失败：{data}")
                return TradingResult(
                    success=False,
                    action="get_orders",
                    error_code="QUERY_FAILED",
                    message=f"查询订单失败：{data}"
                )
                
        except Exception as e:
            logger.error(f"查询订单异常：{e}")
            return TradingResult(
                success=False,
                action="get_orders",
                error_code="EXCEPTION",
                message=f"查询订单异常：{str(e)}"
            )
    
    def get_acc_list(self) -> TradingResult:
        """
        获取账户列表
        
        Returns:
            TradingResult: 账户列表
        """
        conn_check = self._ensure_connected()
        if not conn_check.success:
            return conn_check
        
        try:
            ret, data = self._trade_ctx.get_acc_list()
            
            if ret == RET_OK:
                accounts = data if isinstance(data, list) else []
                logger.info(f"获取账户列表成功，共 {len(accounts)} 个账户")
                return TradingResult(
                    success=True,
                    action="get_acc_list",
                    data=accounts,
                    message=f"获取账户列表成功"
                )
            else:
                logger.error(f"获取账户列表失败：{data}")
                return TradingResult(
                    success=False,
                    action="get_acc_list",
                    error_code="QUERY_FAILED",
                    message=f"获取账户列表失败：{data}"
                )
                
        except Exception as e:
            logger.error(f"获取账户列表异常：{e}")
            return TradingResult(
                success=False,
                action="get_acc_list",
                error_code="EXCEPTION",
                message=f"获取账户列表异常：{str(e)}"
            )


# 便捷函数
def create_trading_service(
    host: str = "127.0.0.1",
    port: int = 11111,
    trd_env: str = "SIMULATE"
) -> TradingService:
    """
    快速创建交易服务对象
    
    Args:
        host: OpenD 服务器地址
        port: OpenD 服务器端口
        trd_env: 交易环境 SIMULATE 或 REAL
        
    Returns:
        TradingService: 交易服务对象
    """
    return TradingService(host=host, port=port, trd_env=trd_env)


if __name__ == "__main__":
    # 测试
    import sys
    import json
    
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # 创建交易服务
    service = create_trading_service(trd_env="SIMULATE")
    
    # 连接
    result = service.connect()
    print(f"连接结果：{json.dumps(result.to_dict(), ensure_ascii=False, indent=2)}")
    
    if service.is_connected():
        # 查询账户列表
        result = service.get_acc_list()
        print(f"\n账户列表：{json.dumps(result.to_dict(), ensure_ascii=False, indent=2)}")
        
        # 查询资金
        result = service.get_funds()
        print(f"\n资金：{json.dumps(result.to_dict(), ensure_ascii=False, indent=2)}")
        
        # 查询持仓
        result = service.get_positions()
        print(f"\n持仓：{json.dumps(result.to_dict(), ensure_ascii=False, indent=2)}")
        
        # 查询订单
        result = service.get_orders()
        print(f"\n订单：{json.dumps(result.to_dict(), ensure_ascii=False, indent=2)}")
        
        # 断开连接
        service.disconnect()
