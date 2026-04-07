"""
OpenAI客户端管理器
使用多例模式管理不同配置的OpenAI客户端实例，提高性能和资源利用率
"""

import hashlib
import threading
import logging
import time
from typing import Dict, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime, timedelta

from openai import OpenAI
from factories.client_factory import get_client_factory, ClientConfig


@dataclass
class ClientInfo:
    """客户端信息"""
    client: OpenAI
    last_used: datetime
    usage_count: int = 0
    is_healthy: bool = True
    last_health_check: Optional[datetime] = None
    error_count: int = 0
    max_errors: int = 5


class ClientManager:
    """
    OpenAI客户端管理器 - 多例模式
    每个唯一配置(api_key, base_url)的客户端只有一个实例
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self._clients: Dict[str, ClientInfo] = {}  # 存储客户端实例的字典
            self._factory = get_client_factory()
            self.logger = logging.getLogger(__name__)
            self._lock = threading.RLock()  # 可重入锁
            self._initialized = True
            self._health_check_interval = 300  # 5分钟健康检查间隔
            self._cleanup_interval = 3600  # 1小时清理间隔
            self._last_cleanup = datetime.now()
            self._last_health_check = datetime.now()
    
    def _generate_config_hash(self, api_key: str, base_url: str, **kwargs) -> str:
        """生成配置的唯一哈希值"""
        # 创建排序后的配置字符串以确保一致性
        config_str = f"{api_key}:{base_url}:{str(sorted(kwargs.items()))}"
        return hashlib.md5(config_str.encode()).hexdigest()
    
    def get_client(self, api_key: str, base_url: str, **kwargs) -> Tuple[OpenAI, bool]:
        """
        获取或创建客户端实例
        
        Args:
            api_key: API密钥
            base_url: 基础URL
            **kwargs: 额外配置参数
            
        Returns:
            (OpenAI客户端, 是否为新创建的客户端)
        """
        config_hash = self._generate_config_hash(api_key, base_url, **kwargs)
        
        # 定期清理和健康检查
        self._periodic_maintenance()
        
        # 双重检查锁定模式获取客户端
        with self._lock:
            if config_hash in self._clients:
                client_info = self._clients[config_hash]
                
                # 检查客户端是否健康
                if not client_info.is_healthy:
                    self.logger.warning(f"客户端 {config_hash} 不健康，重新创建")
                    client_info = self._create_new_client(api_key, base_url, config_hash, **kwargs)
                    self._clients[config_hash] = client_info
                
                # 更新使用信息
                client_info.last_used = datetime.now()
                client_info.usage_count += 1
                
                return client_info.client, False
            else:
                # 创建新客户端
                client_info = self._create_new_client(api_key, base_url, config_hash, **kwargs)
                self._clients[config_hash] = client_info
                
                self.logger.info(f"创建新的OpenAI客户端: {base_url}")
                return client_info.client, True
    
    def _create_new_client(self, api_key: str, base_url: str, config_hash: str, **kwargs) -> ClientInfo:
        """创建新的客户端实例"""
        try:
            # 使用ClientFactory创建客户端
            client = self._factory.create_from_credentials(api_key, base_url, **kwargs)
            
            # 创建客户端信息
            client_info = ClientInfo(
                client=client,
                last_used=datetime.now(),
                last_health_check=datetime.now()
            )
            
            return client_info
        except Exception as e:
            self.logger.error(f"创建客户端失败: {e}")
            raise
    
    def get_client_info(self, api_key: str, base_url: str, **kwargs) -> Optional[ClientInfo]:
        """获取客户端信息"""
        config_hash = self._generate_config_hash(api_key, base_url, **kwargs)
        
        with self._lock:
            return self._clients.get(config_hash)
    
    def mark_client_error(self, api_key: str, base_url: str, **kwargs):
        """标记客户端出错"""
        config_hash = self._generate_config_hash(api_key, base_url, **kwargs)
        
        with self._lock:
            if config_hash in self._clients:
                client_info = self._clients[config_hash]
                client_info.error_count += 1
                
                # 如果错误次数超过阈值，标记为不健康
                if client_info.error_count >= client_info.max_errors:
                    client_info.is_healthy = False
                    self.logger.warning(f"客户端 {config_hash} 错误次数过多，标记为不健康")
    
    def reset_client_health(self, api_key: str, base_url: str, **kwargs):
        """重置客户端健康状态"""
        config_hash = self._generate_config_hash(api_key, base_url, **kwargs)
        
        with self._lock:
            if config_hash in self._clients:
                client_info = self._clients[config_hash]
                client_info.is_healthy = True
                client_info.error_count = 0
                client_info.last_health_check = datetime.now()
    
    def _periodic_maintenance(self):
        """定期维护：清理不活跃客户端和健康检查"""
        now = datetime.now()
        
        # 清理不活跃的客户端
        if (now - self._last_cleanup).seconds >= self._cleanup_interval:
            self._cleanup_inactive_clients()
            self._last_cleanup = now
        
        # 健康检查
        if (now - self._last_health_check).seconds >= self._health_check_interval:
            self._health_check_clients()
            self._last_health_check = now
    
    def _cleanup_inactive_clients(self):
        """清理长时间未使用的客户端"""
        now = datetime.now()
        inactive_threshold = timedelta(hours=2)  # 2小时未使用视为不活跃
        
        with self._lock:
            to_remove = []
            for config_hash, client_info in self._clients.items():
                if now - client_info.last_used > inactive_threshold:
                    to_remove.append(config_hash)
            
            for config_hash in to_remove:
                del self._clients[config_hash]
                self.logger.info(f"清理不活跃客户端: {config_hash}")
    
    def _health_check_clients(self):
        """检查所有客户端的健康状态"""
        now = datetime.now()
        
        with self._lock:
            for config_hash, client_info in self._clients.items():
                # 跳过最近检查过的健康客户端
                if (client_info.is_healthy and 
                    client_info.last_health_check and 
                    (now - client_info.last_health_check).seconds < self._health_check_interval):
                    continue
                
                try:
                    # 执行简单的健康检查 - 尝试获取模型列表
                    models = client_info.client.models.list()
                    if models.data:
                        client_info.is_healthy = True
                        client_info.error_count = 0
                        client_info.last_health_check = now
                except Exception as e:
                    self.logger.warning(f"客户端 {config_hash} 健康检查失败: {e}")
                    client_info.error_count += 1
                    if client_info.error_count >= client_info.max_errors:
                        client_info.is_healthy = False
    
    def clear_all(self):
        """清除所有客户端实例"""
        with self._lock:
            self._clients.clear()
            self.logger.info("已清除所有客户端实例")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取客户端管理器统计信息"""
        with self._lock:
            total_clients = len(self._clients)
            healthy_clients = sum(1 for c in self._clients.values() if c.is_healthy)
            total_usage = sum(c.usage_count for c in self._clients.values())
            
            return {
                "total_clients": total_clients,
                "healthy_clients": healthy_clients,
                "unhealthy_clients": total_clients - healthy_clients,
                "total_usage": total_usage,
                "last_cleanup": self._last_cleanup.isoformat(),
                "last_health_check": self._last_health_check.isoformat()
            }


# 全局客户端管理器实例
_client_manager = None


def get_client_manager() -> ClientManager:
    """获取全局客户端管理器实例"""
    global _client_manager
    if _client_manager is None:
        _client_manager = ClientManager()
    return _client_manager


def get_client(api_key: str, base_url: str = None, **kwargs) -> OpenAI:
    """
    获取OpenAI客户端实例的便捷函数
    
    Args:
        api_key: API密钥
        base_url: 基础URL，如果为None则使用默认配置
        **kwargs: 额外配置参数
        
    Returns:
        OpenAI客户端实例
    """
    # 如果没有提供base_url，使用默认配置
    if base_url is None:
        from config.settings import get_settings
        settings = get_settings()
        base_url = settings.api.base_url
    
    manager = get_client_manager()
    client, _ = manager.get_client(api_key, base_url, **kwargs)
    return client


def get_default_client() -> OpenAI:
    """
    获取默认配置的OpenAI客户端
    
    Returns:
        OpenAI客户端实例
    """
    from config.settings import get_settings
    settings = get_settings()
    
    if not settings.api.api_keys:
        raise ValueError("没有配置API密钥")
    
    api_key = settings.api.api_keys[0]
    base_url = settings.api.base_url
    
    return get_client(api_key, base_url)