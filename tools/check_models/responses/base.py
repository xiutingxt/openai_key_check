"""
Responses API基础类和工具
"""

import base64
import json
import mimetypes
import os
import time
from time import sleep
from typing import Dict, Any

from openai import OpenAI, InternalServerError

from config.const import Prompts


class ResponsesService:
    """OpenAI Responses API服务封装"""
    
    def __init__(self, client: OpenAI):
        self.client = client
        self._validate_client()
    
    def _validate_client(self):
        """验证客户端配置"""
        if not self.client.api_key:
            raise ValueError("OpenAI API key is required")
        if not self.client.base_url:
            raise ValueError("OpenAI base URL is required")
    
    def create_response(self, model: str, input_data: Any, **params) -> Any:
        """创建Responses API请求"""
        # 参数验证
        self._validate_request_params(model, input_data, params)
        
        try:
            response = self.client.responses.create(
                model=model,
                input=input_data,
                **params
            )
            return response
        except Exception as e:
            print(f"API request failed: {e}")
            raise
    
    def _validate_request_params(self, model: str, input_data: Any, params: dict):
        """验证请求参数"""
        if not isinstance(model, str) or not model.strip():
            raise ValueError("Model name must be a non-empty string")
        if input_data is None:
            raise ValueError("Input data cannot be None")
        
        # 验证特定参数
        if 'temperature' in params:
            temp = params['temperature']
            if not isinstance(temp, (int, float)) or not (0 <= temp <= 2):
                raise ValueError("Temperature must be between 0 and 2")
        
        if 'top_p' in params:
            top_p = params['top_p']
            if not isinstance(top_p, (int, float)) or not (0 <= top_p <= 1):
                raise ValueError("Top_p must be between 0 and 1")
        
        if 'max_output_tokens' in params:
            max_tokens = params['max_output_tokens']
            if not isinstance(max_tokens, int) or max_tokens <= 0:
                raise ValueError("Max_output_tokens must be a positive integer")
    
    def safe_retrieve(self, response_id: str, retries: int = 5) -> Any:
        """安全检索响应，支持重试"""
        if not response_id or not isinstance(response_id, str):
            raise ValueError("Response ID must be a non-empty string")
        
        for i in range(retries):
            try:
                return self.client.responses.retrieve(response_id)
            except InternalServerError as e:
                print(f"Retrieve failed, exception: {e}, retrying... {i + 1}")
                time.sleep(1)
            except Exception as e:
                print(f"Unexpected error during retrieve: {e}")
                if i == retries - 1:
                    raise
                time.sleep(1)
        raise Exception(f"Failed to retrieve response after {retries} retries")


from tools.check_models.check_process import BaseCheckProcess
from utils.logging_config import get_logger

logger = get_logger(__name__)


class ParameterChecker(BaseCheckProcess):
    """Responses API参数检查器基类 - 兼容BaseCheckProcess"""
    
    def __init__(self, client: OpenAI, model: str):
        super().__init__(client, model)
        self.service = ResponsesService(client)
    
    def check(self, model: str) -> bool:
        """检查参数是否有效，返回True表示有效"""
        raise NotImplementedError("Subclasses must implement check method")
    
    def execute(self):
        """执行检查流程 - 兼容BaseCheckProcess接口"""
        try:
            result = self.check(self.model)
            if not result:
                raise Exception(f"Parameter check failed for {self.__class__.__name__}")
            return result
        except Exception as e:
            logger.error(f"Error in {self.__class__.__name__}: {e}")
            raise


class ParameterCheckerWithService(BaseCheckProcess):
    """支持额外参数的Responses API检查器基类"""
    
    def __init__(self, client: OpenAI, model: str):
        super().__init__(client, model)
        self.service = ResponsesService(client)
    
    def check(self, model: str, **kwargs) -> bool:
        """检查参数是否有效，支持额外参数"""
        raise NotImplementedError("Subclasses must implement check method")
    
    def execute(self, **kwargs):
        """执行检查流程 - 支持额外参数"""
        try:
            result = self.check(self.model, **kwargs)
            if not result:
                raise Exception(f"Parameter check failed for {self.__class__.__name__}")
            return result
        except Exception as e:
            logger.error(f"Error in {self.__class__.__name__}: {e}")
            raise