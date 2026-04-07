"""
Responses API基础参数检查器 - 兼容BaseCheckProcess
"""

from typing import Dict, Any
from time import sleep
from .base import ParameterCheckerWithService
from config.const import Prompts
from utils.logging_config import get_logger

logger = get_logger(__name__)


class BackgroundChecker(ParameterCheckerWithService):
    """background参数检查器"""
    
    def check(self, model: str, background: bool = False) -> bool:
        """检查background参数是否有效"""
        try:
            response = self.service.create_response(
                model, Prompts.LONG_STORY, background=background
            )
            task_id = response.id
            logger.info(f"Task ID: {task_id}, Status: {response.status}")
            
            resp = response
            while resp.status in {"queued", "in_progress"}:
                logger.info(f"Current status: {resp.status}")
                sleep(2)
                resp = self.service.safe_retrieve(task_id)

            logger.info(f"Final status: {resp.status}\nOutput:\n{resp.output_text}")
            return resp.status == "completed"
        except Exception as e:
            logger.error(f'Error checking background: {e}')
            return False


class TemperatureChecker(ParameterCheckerWithService):
    """temperature参数检查器"""
    
    def check(self, model: str, temperature: float = 0) -> bool:
        """检查temperature参数是否有效"""
        try:
            resp = self.service.create_response(
                model, Prompts.MORNING_POEM, temperature=temperature
            )
            logger.info(f'temperature is {temperature}')
            logger.info(resp.output_text)
            return True
        except Exception as e:
            logger.error(f'Error checking temperature: {e}')
            return False


class TopPChecker(ParameterCheckerWithService):
    """top_p参数检查器"""
    
    def check(self, model: str, top_p: float = 1) -> bool:
        """检查top_p参数是否有效"""
        try:
            resp = self.service.create_response(
                model, Prompts.MORNING_POEM, top_p=top_p
            )
            logger.info(f'top_p is {top_p}')
            logger.info(resp.output_text)
            return True
        except Exception as e:
            logger.error(f'Error checking top_p: {e}')
            return False


class TopLogProbsChecker(ParameterCheckerWithService):
    """top_logprobs参数检查器"""
    
    def check(self, model: str, top_logprobs: int = 1) -> bool:
        """检查top_logprobs参数是否有效"""
        try:
            resp = self.service.create_response(
                model, Prompts.MORNING_POEM, top_logprobs=top_logprobs
            )
            logger.info(f'top_logprobs is {top_logprobs}')
            logger.info(resp.output_text)
            logger.info(resp.model_dump_json())
            return True
        except Exception as e:
            logger.error(f'Error checking top_logprobs: {e}')
            return False


class MaxOutputTokensChecker(ParameterCheckerWithService):
    """max_output_tokens参数检查器"""
    
    def check(self, model: str, max_output_tokens: int = 50) -> bool:
        """检查max_output_tokens参数是否有效"""
        try:
            resp = self.service.create_response(
                model, Prompts.LONG_STORY, max_output_tokens=max_output_tokens
            )
            logger.info(resp.output_text)
            logger.info(f'output tokens: {resp.usage.output_tokens}')
            
            is_valid = (resp.usage.output_tokens <= max_output_tokens and resp.output_text and
                        len(resp.output_text) <= max_output_tokens)
            return is_valid
        except Exception as e:
            logger.error(f'Error checking max_output_tokens: {e}')
            return False