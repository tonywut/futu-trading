#!/usr/bin/env python3
"""
富途OpenAPI连接管理模块
负责与OpenD网关建立和维护连接
"""

import logging
import time
from typing import Optional, Callable
from futu import OpenQuoteContext, OpenSecTradeContext

logger = logging.getLogger(__name__)


class FutuConnection:
    """富途API连接管理器"""
    
    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 11111,
        is_encrypt: bool = False,
        auto_reconnect: bool = True
    ):
        """
        初始化连接配置
        
        Args:
            host: OpenD服务器地址
            port: OpenD服务器端口
            is_encrypt: 是否启用加密
            auto_reconnect: 是否自动重连
        """
        self.host = host
        self.port = port
        self.is_encrypt = is_encrypt
        self.auto_reconnect = auto_reconnect
        
        self._quote_ctx: Optional[OpenQuoteContext] = None
        self._trade_ctx: Optional[OpenSecTradeContext] = None
        self._connected = False
        self._last_error: Optional[str] = None
        
    def connect(self) -> bool:
        """
        建立与OpenD的连接
        
        Returns:
            bool: 连接是否成功
        """
        try:
            logger.info(f"正在连接OpenD: {self.host}:{self.port}")
            
            # 创建行情连接
            self._quote_ctx = OpenQuoteContext(
                host=self.host,
                port=self.port,
                is_encrypt=self.is_encrypt
            )
            
            # 创建交易连接
            self._trade_ctx = OpenSecTradeContext(
                host=self.host,
                port=self.port,
                is_encrypt=self.is_encrypt
            )
            
            self._connected = True
            self._last_error = None
            logger.info("OpenD连接成功")
            return True
            
        except Exception as e:
            self._last_error = str(e)
            logger.error(f"OpenD连接失败: {e}")
            return False
    
    def disconnect(self) -> None:
        """断开连接"""
        try:
            if self._quote_ctx:
                self._quote_ctx.close()
                self._quote_ctx = None
            if self._trade_ctx:
                self._trade_ctx.close()
                self._trade_ctx = None
            self._connected = False
            logger.info("OpenD连接已断开")
        except Exception as e:
            logger.error(f"断开连接时出错: {e}")
    
    def is_connected(self) -> bool:
        """检查连接状态"""
        return self._connected and self._quote_ctx is not None
    
    def reconnect(self) -> bool:
        """重新连接"""
        logger.info("正在重新连接...")
        self.disconnect()
        time.sleep(1)
        return self.connect()
    
    @property
    def quote_context(self) -> Optional[OpenQuoteContext]:
        """获取行情连接上下文"""
        return self._quote_ctx
    
    @property
    def trade_context(self) -> Optional[OpenSecTradeContext]:
        """获取交易连接上下文"""
        return self._trade_ctx
    
    def check_and_reconnect(self) -> bool:
        """检查连接并在断开时自动重连"""
        if not self.is_connected() and self.auto_reconnect:
            return self.reconnect()
        return self.is_connected()
    
    def get_last_error(self) -> Optional[str]:
        """获取最后一次错误信息"""
        return self._last_error


class ConnectionPool:
    """连接池（用于管理多个账户连接）"""
    
    def __init__(self):
        self._connections: dict[str, FutuConnection] = {}
    
    def add_connection(
        self,
        name: str,
        host: str = "127.0.0.1",
        port: int = 11111
    ) -> FutuConnection:
        """添加新连接"""
        conn = FutuConnection(host=host, port=port)
        self._connections[name] = conn
        return conn
    
    def get_connection(self, name: str) -> Optional[FutuConnection]:
        """获取指定连接"""
        return self._connections.get(name)
    
    def remove_connection(self, name: str) -> None:
        """移除连接"""
        if name in self._connections:
            self._connections[name].disconnect()
            del self._connections[name]
    
    def close_all(self) -> None:
        """关闭所有连接"""
        for conn in self._connections.values():
            conn.disconnect()
        self._connections.clear()


# 便捷函数
def create_connection(
    host: str = "127.0.0.1",
    port: int = 11111
) -> FutuConnection:
    """
    快速创建连接对象
    
    Args:
        host: OpenD服务器地址
        port: OpenD服务器端口
        
    Returns:
        FutuConnection: 连接对象
    """
    return FutuConnection(host=host, port=port)


if __name__ == "__main__":
    # 测试连接
    logging.basicConfig(level=logging.INFO)
    
    conn = create_connection()
    if conn.connect():
        print("连接成功!")
        print(f"行情连接: {conn.quote_context}")
        print(f"交易连接: {conn.trade_context}")
        conn.disconnect()
    else:
        print(f"连接失败: {conn.get_last_error()}")
