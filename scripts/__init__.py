#!/usr/bin/env python3
"""富途交易执行接口 - 被动交易服务"""

from .trading_executor import TradingService, TradingResult
from .connection import FutuConnection, ConnectionPool, create_connection
from .market_data import MarketData, subscribe_stocks
from .openclaw_agent import FutuTradingAgent

__all__ = [
    'TradingService',
    'TradingResult',
    'FutuConnection',
    'ConnectionPool',
    'create_connection',
    'MarketData',
    'subscribe_stocks',
    'FutuTradingAgent'
]
