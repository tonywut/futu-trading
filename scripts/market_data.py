#!/usr/bin/env python3
"""
富途行情数据模块
支持订阅/取消订阅实时行情、获取K线、盘口等数据
"""

import logging
from typing import List, Optional, Callable
from futu import KLType, SubType, RET_OK
from scripts.connection import FutuConnection

logger = logging.getLogger(__name__)


class MarketData:
    """行情数据管理器"""
    
    # K线类型映射
    KL_MAP = {
        "1M": KLType.K_1M,
        "5M": KLType.K_5M,
        "15M": KLType.K_15M,
        "30M": KLType.K_30M,
        "60M": KLType.K_60M,
        "DAY": KLType.K_DAY,
        "WEEK": KLType.K_WEEK,
        "MONTH": KLType.K_MON
    }
    
    def __init__(self, connection: FutuConnection):
        """
        初始化行情模块
        
        Args:
            connection: 已连接的FutuConnection对象
        """
        self.conn = connection
        self._subscribed_codes: set = set()
        self._handlers: dict = {}
        
    def subscribe_quote(self, codes: List[str]) -> tuple:
        """
        订阅实时报价
        
        Args:
            codes: 股票代码列表，如 ["HK.00700", "US.AAPL"]
            
        Returns:
            tuple: (RET_OK, data) 或 (RET_ERROR, message)
        """
        if not self.conn.is_connected():
            logger.error("未连接到OpenD")
            return (1, "未连接到OpenD")
            
        try:
            ret, data = self.conn.quote_context.subscribe(codes, [SubType.QUOTE])
            if ret == RET_OK:
                self._subscribed_codes.update(codes)
                logger.info(f"成功订阅行情: {codes}")
            else:
                logger.error(f"订阅行情失败: {data}")
            return (ret, data)
        except Exception as e:
            logger.error(f"订阅行情异常: {e}")
            return (1, str(e))
    
    def unsubscribe_quote(self, codes: List[str]) -> tuple:
        """
        取消订阅实时报价
        
        Args:
            codes: 股票代码列表
        """
        try:
            ret, data = self.conn.quote_context.unsubscribe(codes, [SubType.QUOTE])
            if ret == RET_OK:
                self._subscribed_codes.difference_update(codes)
                logger.info(f"成功取消订阅: {codes}")
            return (ret, data)
        except Exception as e:
            logger.error(f"取消订阅异常: {e}")
            return (1, str(e))
    
    def get_kline(
        self,
        code: str,
        kl_type: str = "DAY",
        count: int = 100,
        start: Optional[str] = None,
        end: Optional[str] = None
    ) -> tuple:
        """
        获取K线数据
        
        Args:
            code: 股票代码，如 "HK.00700"
            kl_type: K线类型，可选 "1M", "5M", "15M", "30M", "60M", "DAY", "WEEK", "MONTH"
            count: 获取数量
            start: 开始时间，格式 YYYY-MM-DD
            end: 结束时间，格式 YYYY-MM-DD
            
        Returns:
            tuple: (RET_OK, DataFrame) 或 (RET_ERROR, message)
        """
        if not self.conn.is_connected():
            return (1, "未连接到OpenD")
            
        try:
            kl_enum = self.KL_MAP.get(kl_type, KLType.K_DAY)
            ret, data = self.conn.quote_context.get_history_kl_quota(
                get_detail=False
            )
            if ret != RET_OK:
                return (ret, data)
                
            ret, data = self.conn.quote_context.request_history_kline(
                code,
                start=start,
                end=end,
                ktype=kl_enum,
                max_count=count
            )
            
            if ret == RET_OK:
                logger.info(f"成功获取 {code} 的 {kl_type} K线数据，共 {len(data)} 条")
            else:
                logger.error(f"获取K线失败: {data}")
            return (ret, data)
            
        except Exception as e:
            logger.error(f"获取K线异常: {e}")
            return (1, str(e))
    
    def get_snapshot(self, codes: List[str]) -> tuple:
        """
        获取实时快照
        
        Args:
            codes: 股票代码列表
            
        Returns:
            tuple: (RET_OK, DataFrame) 或 (RET_ERROR, message)
        """
        if not self.conn.is_connected():
            return (1, "未连接到OpenD")
            
        try:
            ret, data = self.conn.quote_context.get_market_snapshot(codes)
            if ret == RET_OK:
                logger.info(f"成功获取 {len(codes)} 只股票的快照")
            else:
                logger.error(f"获取快照失败: {data}")
            return (ret, data)
            
        except Exception as e:
            logger.error(f"获取快照异常: {e}")
            return (1, str(e))
    
    def get_order_book(self, code: str, num: int = 10) -> tuple:
        """
        获取买卖十档盘口
        
        Args:
            code: 股票代码
            num: 档位数量，默认10
            
        Returns:
            tuple: (RET_OK, data) 或 (RET_ERROR, message)
        """
        if not self.conn.is_connected():
            return (1, "未连接到OpenD")
            
        try:
            ret, data = self.conn.quote_context.get_order_book(code, num=num)
            return (ret, data)
            
        except Exception as e:
            logger.error(f"获取盘口异常: {e}")
            return (1, str(e))
    
    def get_stock_basicinfo(self, market: str, stock_type: str = "STOCK") -> tuple:
        """
        获取股票基础信息
        
        Args:
            market: 市场，如 "HK", "US", "SH", "SZ"
            stock_type: 股票类型，如 "STOCK", "INDEX", "ETF"
            
        Returns:
            tuple: (RET_OK, DataFrame) 或 (RET_ERROR, message)
        """
        if not self.conn.is_connected():
            return (1, "未连接到OpenD")
            
        try:
            ret, data = self.conn.quote_context.get_stock_basicinfo(
                market=market,
                stock_type=stock_type
            )
            return (ret, data)
            
        except Exception as e:
            logger.error(f"获取股票信息异常: {e}")
            return (1, str(e))
    
    def set_handler(self, handler_type: str, handler: Callable) -> None:
        """
        设置推送数据处理器
        
        Args:
            handler_type: 处理器类型，如 "QUOTE", "KLINE", "ORDER_BOOK"
            handler: 回调函数
        """
        self._handlers[handler_type] = handler
        
    def on_quote_update(self, handler: Callable) -> None:
        """
        设置行情推送回调
        
        Args:
            handler: 回调函数，接收 (code, price, data) 参数
        """
        self.set_handler("QUOTE", handler)


# 便捷函数
def subscribe_stocks(connection: FutuConnection, codes: List[str]) -> tuple:
    """
    快速订阅股票行情
    
    Args:
        connection: FutuConnection连接对象
        codes: 股票代码列表
        
    Returns:
        tuple: (RET_OK, data) 或 (RET_ERROR, message)
    """
    market = MarketData(connection)
    return market.subscribe_quote(codes)


if __name__ == "__main__":
    # 测试
    import sys
    sys.path.insert(0, "..")
    from scripts.connection import create_connection
    
    logging.basicConfig(level=logging.INFO)
    
    conn = create_connection()
    if conn.connect():
        market = MarketData(conn)
        
        # 订阅行情
        ret, data = market.subscribe_quote(["HK.00700", "US.AAPL"])
        print(f"订阅结果: {ret}, {data}")
        
        # 获取快照
        ret, data = market.get_snapshot(["HK.00700"])
        if ret == 0:
            print(f"快照数据:\n{data}")
        
        # 获取K线
        ret, data = market.get_kline("US.AAPL", kl_type="DAY", count=5)
        if ret == 0:
            print(f"K线数据:\n{data}")
        
        conn.disconnect()
