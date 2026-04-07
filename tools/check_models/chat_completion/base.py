"""
ChatCompletion API基础类
"""

from typing import Dict, Any
from openai import OpenAI
from config.const import Prompts
from utils.client import chat_create
from utils.logging_config import get_logger

logger = get_logger(__name__)


class ChatCompletionService:
    """OpenAI聊天完成服务封装"""
    
    def __init__(self, client: OpenAI):
        self.client = client
    
    def create_completion(self, model: str, prompt: str, **params) -> Any:
        """创建聊天完成请求"""
        if not isinstance(model, str) or not model:
            raise ValueError("Model name must be a non-empty string")
        if not isinstance(prompt, str) or not prompt:
            raise ValueError("Prompt must be a non-empty string")
            
        completion = chat_create(
            client=self.client,
            model=model,
            prompt=prompt,
            **params
        )
        return completion