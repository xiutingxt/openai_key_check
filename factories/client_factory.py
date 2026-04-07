"""
统一的客户端工厂
支持代理、重试、连接池等高级配置
"""

import os
import httpx
import logging
from typing import Optional, Dict, Any, List
from openai import OpenAI
from dataclasses import dataclass

from config.settings import get_settings


@dataclass
class ClientConfig:
    """客户端配置"""
    api_key: str
    base_url: str
    timeout: int = 30
    max_retries: int = 3
    max_connections: int = 10
    max_keepalive_connections: int = 5
    proxy_url: Optional[str] = None
    custom_headers: Optional[Dict[str, str]] = None


class ClientFactory:
    """OpenAI客户端工厂"""
    
    def __init__(self):
        self.settings = get_settings()
        self.logger = logging.getLogger(__name__)
    
    def create_client(self, config: ClientConfig) -> OpenAI:
        """
        创建配置好的OpenAI客户端
        
        Args:
            config: 客户端配置
            
        Returns:
            配置好的OpenAI客户端
        """
        try:
            # 创建HTTP客户端配置
            http_client_config = {
                "timeout": httpx.Timeout(
                    connect=config.timeout / 3,  # 连接超时为总超时的1/3
                    read=config.timeout * 2 / 3,  # 读取超时为总超时的2/3
                    write=config.timeout,  # 写入超时
                    pool=config.timeout  # 连接池超时
                ),
                "limits": httpx.Limits(
                    max_connections=config.max_connections,
                    max_keepalive_connections=config.max_keepalive_connections
                )
            }
            
            # 配置代理
            if config.proxy_url:
                http_client_config["transport"] = httpx.HTTPTransport(
                    proxy=config.proxy_url
                )
                self.logger.info(f"使用代理: {config.proxy_url}")
            
            # 创建HTTP客户端
            http_client = httpx.Client(**http_client_config)
            
            # 创建OpenAI客户端
            client_kwargs = {
                "api_key": config.api_key,
                "base_url": config.base_url,
                "http_client": http_client,
                "max_retries": config.max_retries
            }
            
            # 添加自定义头部
            if config.custom_headers:
                client_kwargs["default_headers"] = config.custom_headers
            
            client = OpenAI(**client_kwargs)
            
            self.logger.info(f"成功创建客户端: {config.base_url}")
            return client
            
        except Exception as e:
            self.logger.error(f"创建客户端失败: {e}")
            raise
    
    def create_from_credentials(self, api_key: str, base_url: str, **kwargs) -> OpenAI:
        """
        从凭据创建客户端
        
        Args:
            api_key: API密钥
            base_url: 基础URL
            **kwargs: 额外配置参数
            
        Returns:
            OpenAI客户端
        """
        config = ClientConfig(
            api_key=api_key,
            base_url=base_url,
            timeout=kwargs.get('timeout', self.settings.api.timeout),
            max_retries=kwargs.get('max_retries', self.settings.api.max_retries),
            max_connections=kwargs.get('max_connections', self.settings.api.concurrent_limit * 2),
            proxy_url=kwargs.get('proxy_url', os.getenv("HTTP_PROXY") or os.getenv("HTTPS_PROXY"))
        )
        
        return self.create_client(config)
    
    def create_all_clients(self) -> List[Dict[str, Any]]:
        """
        创建所有配置的客户端
        
        Returns:
            客户端信息列表，包含客户端和配置信息
        """
        clients = []
        credentials = self.settings.get_api_credentials()
        
        for i, cred in enumerate(credentials):
            try:
                client = self.create_from_credentials(
                    api_key=cred["api_key"],
                    base_url=cred["base_url"]
                )
                
                clients.append({
                    "client": client,
                    "config": cred,
                    "index": i
                })
                
                self.logger.info(f"客户端 {i+1}/{len(credentials)} 创建成功")
                
            except Exception as e:
                self.logger.error(f"客户端 {i+1} 创建失败: {e}")
                continue
        
        self.logger.info(f"成功创建 {len(clients)}/{len(credentials)} 个客户端")
        return clients
    
    def test_client_connectivity(self, client: OpenAI) -> bool:
        """
        测试客户端连接性
        
        Args:
            client: OpenAI客户端
            
        Returns:
            连接是否成功
        """
        try:
            # 尝试获取模型列表来测试连接
            response = client.models.list()
            self.logger.info("客户端连接测试成功")
            return True
        except Exception as e:
            self.logger.error(f"客户端连接测试失败: {e}")
            return False
    
    def get_available_models(self, client: OpenAI) -> List[str]:
        """
        获取可用模型列表
        
        Args:
            client: OpenAI客户端
            
        Returns:
            模型名称列表
        """
        try:
            response = client.models.list()
            models = [model.id for model in response.data]
            self.logger.info(f"获取到 {len(models)} 个可用模型")
            return models
        except Exception as e:
            self.logger.error(f"获取模型列表失败: {e}")
            return []
    
    def create_client_with_fallback(self, api_keys: List[str], base_urls: List[str]) -> Optional[OpenAI]:
        """
        创建客户端，支持故障转移
        
        Args:
            api_keys: API密钥列表
            base_urls: 基础URL列表
            
        Returns:
            可用的OpenAI客户端，如果都不可用则返回None
        """
        for api_key in api_keys:
            for base_url in base_urls:
                try:
                    client = self.create_from_credentials(api_key, base_url)
                    if self.test_client_connectivity(client):
                        self.logger.info(f"成功创建可用客户端: {base_url}")
                        return client
                    else:
                        self.logger.warning(f"客户端不可用: {base_url}")
                except Exception as e:
                    self.logger.warning(f"尝试 {base_url} 失败: {e}")
                    continue
        
        self.logger.error("所有客户端都无法创建或连接")
        return None


# 全局客户端工厂实例
client_factory = ClientFactory()


def get_client_factory() -> ClientFactory:
    """获取客户端工厂实例"""
    return client_factory


def create_default_client() -> Optional[OpenAI]:
    """创建默认客户端"""
    settings = get_settings()
    credentials = settings.get_api_credentials()
    
    if not credentials:
        return None
    
    # 使用第一个凭据创建客户端
    first_cred = credentials[0]
    return client_factory.create_from_credentials(
        api_key=first_cred["api_key"],
        base_url=first_cred["base_url"]
    )


if __name__ == "__main__":
    # 测试客户端工厂
    factory = get_client_factory()
    
    # 创建所有客户端
    clients = factory.create_all_clients()
    print(f"创建了 {len(clients)} 个客户端")
    
    # 测试第一个客户端
    if clients:
        client_info = clients[0]
        client = client_info["client"]
        
        # 测试连接
        is_connected = factory.test_client_connectivity(client)
        print(f"客户端连接状态: {is_connected}")
        
        # 获取模型列表
        if is_connected:
            models = factory.get_available_models(client)
            print(f"可用模型数量: {len(models)}")
            if models:
                print(f"前5个模型: {models[:5]}")