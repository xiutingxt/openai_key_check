from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from time import time
from openai import OpenAI

from config.const import DEFAULT_MODEL
from models.models import CheckResult, CheckStatus
from utils.client import chat_create
from factories.client_manager import get_client_manager


class KeyChecker:
    """API密钥检查器类"""
    
    def __init__(self, model: str, base_url: str = None, timeout: int = 30):
        """
        初始化密钥检查器
        :param model: 要测试的模型
        :param base_url: API基础URL，如果为None则使用默认配置
        :param timeout: 超时时间
        """
        # 如果没有提供base_url，使用默认配置
        if base_url is None:
            from config.settings import get_settings
            settings = get_settings()
            base_url = settings.api.base_url
        
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self.manager = get_client_manager()
    
    def check_single_key(self, api_key: str) -> CheckResult:
        """
        检查单个密钥
        :param api_key: API密钥
        :return: 检查结果
        """
        start_time = time()
        success = False
        error_msg = None
        response_time = None

        try:
            # 使用客户端管理器获取客户端
            client, is_new = self.manager.get_client(
                api_key=api_key,
                base_url=self.base_url,
                timeout=self.timeout
            )
            
            # 调用chat_create进行API测试
            response = chat_create(client, self.model)
            
            # 计算响应时间
            response_time = round((time() - start_time) * 1000, 2)
            success = True
            
        except Exception as e:
            response_time = round((time() - start_time) * 1000, 2)
            error_msg = str(e)
            # 标记客户端错误
            self.manager.mark_client_error(api_key=api_key, base_url=self.base_url)
        
        return CheckResult(
            check_name="check_keys",
            model=self.model,
            status=CheckStatus.SUCCESS if success else CheckStatus.FAILED,
            message=api_key,
            response_time=response_time if success else None,
            error=error_msg if not success else None,
        )
    
    def check_multiple_keys(self, key_list: List[str]) -> List[CheckResult]:
        """
        检查多个密钥
        :param key_list: API密钥列表
        :return: 检查结果列表
        """
        results = []
        for api_key in key_list:
            result = self.check_single_key(api_key)
            results.append(result)
        return results
    
    def get_statistics(self, results: List[CheckResult]) -> Dict[str, Any]:
        """
        获取检查结果统计信息
        :param results: 检查结果列表
        :return: 统计信息字典
        """
        total = len(results)
        success_count = sum(1 for r in results if r.status == CheckStatus.SUCCESS)
        failed_count = total - success_count
        
        success_times = [r.response_time for r in results if r.response_time is not None]
        avg_time = sum(success_times) / len(success_times) if success_times else 0
        
        return {
            "total": total,
            "success": success_count,
            "failed": failed_count,
            "success_rate": round(success_count / total * 100, 2) if total > 0 else 0,
            "avg_response_time": round(avg_time, 2)
        }


def check_keys_with_results(key_list: List[str], model: str, base_url: str = None, timeout: int = 30) -> List[CheckResult]:
    """
    检查密钥列表并返回结构化结果（保持向后兼容）
    :param key_list: API密钥列表
    :param model: 要测试的模型
    :param base_url: API基础URL，如果为None则使用默认配置
    :param timeout: 超时时间
    :return: 检查结果列表
    """
    checker = KeyChecker(model, base_url, timeout)
    return checker.check_multiple_keys(key_list)
