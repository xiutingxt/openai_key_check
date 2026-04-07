import os
from openai import OpenAI

from config.const import MAX_RETRIES
from utils.retry_decorator import RetryDecorator
from .base_check_process import BaseCheckProcess
from utils.logging_config import get_logger

logger = get_logger(__name__)


class ReasoningCheckProcess(BaseCheckProcess):
    """
    检查推理能力的流程
    """
    def __init__(self, client: OpenAI, model: str, prompt: str = "How much wood would a woodchuck chuck?"):
        super().__init__(client, model)
        self.prompt = prompt

    @RetryDecorator(max_retries=MAX_RETRIES)
    def execute(self):
        try:
            response = self.client.responses.create(
                model=self.model,
                input=self.prompt,
                reasoning={"effort": "high"}
            )
            logger.info(response)
        except Exception as e:
            # 检查是否是模型不支持推理功能的错误
            error_msg = str(e).lower()
            if any(keyword in error_msg for keyword in [
                "not supported", "unsupported", "invalid_request_error", 
                "reasoning", "model does not support", "capability"
            ]):
                logger.warning(f"模型不支持推理功能: {e}")
                raise Exception(f"模型不支持推理功能: {e}")
            else:
                logger.error(f"推理能力检查失败: {e}")
                raise