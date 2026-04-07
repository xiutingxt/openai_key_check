"""
ChatCompletion API token相关参数检查器
"""

from typing import Dict, Any
from openai import OpenAI
from config.const import Prompts
from tools.check_models.check_process import BaseCheckProcess
from utils.logging_config import get_logger
from .base import ChatCompletionService

logger = get_logger(__name__)


class TokenLimitChecker(BaseCheckProcess):
    """token限制参数检查器"""
    
    def __init__(self, client: OpenAI, model: str):
        super().__init__(client, model)
        self.service = ChatCompletionService(client)
    
    def _check_max_completion_tokens(self, max_completion_tokens: int = 50) -> bool:
        """检查max_completion_tokens参数"""
        try:
            completion = self.service.create_completion(
                self.model, Prompts.LONG_STORY, max_completion_tokens=max_completion_tokens
            )
            choice = completion.choices[0]
            logger.info(f'max_completion_tokens is {max_completion_tokens}')
            logger.info(f"finish_reason: {choice.finish_reason}")
            logger.info(f"completion_tokens: {completion.usage.completion_tokens}")
            
            is_valid = (choice.finish_reason == 'length' and
                        completion.usage.completion_tokens <= max_completion_tokens and
                        len(choice.message.content) <= max_completion_tokens)
            logger.info(f'param max_completion_tokens is {"valid" if is_valid else "invalid"}')
            return is_valid
        except Exception as e:
            logger.error(f'Error checking max_completion_tokens: {e}')
            return False
    
    def _check_max_tokens(self, max_tokens: int = 50) -> bool:
        """检查max_tokens参数"""
        try:
            completion = self.service.create_completion(
                self.model, Prompts.LONG_STORY, max_tokens=max_tokens
            )
            choice = completion.choices[0]
            logger.info(f'max_tokens is {max_tokens}')
            logger.info(f"finish_reason: {choice.finish_reason}")
            logger.info(f"completion_tokens: {completion.usage.completion_tokens}")
            
            is_valid = (choice.finish_reason == 'length' and
                        completion.usage.completion_tokens <= max_tokens
                        and len(choice.message.content) <= max_tokens)
            logger.info(f'param max_tokens is {"valid" if is_valid else "invalid"}')
            return is_valid
        except Exception as e:
            logger.error(f'Error checking max_tokens: {e}')
            return False
    
    def execute(self):
        """检查token限制参数"""
        try:
            max_tokens_valid = self._check_max_tokens()
            max_completion_tokens_valid = self._check_max_completion_tokens()
            
            is_valid = max_tokens_valid or max_completion_tokens_valid
            
            if not is_valid:
                raise Exception("token限制参数检查失败")
        except Exception as e:
            logger.error(f'Error checking token limits: {e}')
            raise