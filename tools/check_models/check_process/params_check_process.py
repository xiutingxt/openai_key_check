import os
from openai import OpenAI

from config.const import MAX_RETRIES
from utils.retry_decorator import RetryDecorator
from .base_check_process import BaseCheckProcess
from utils.logging_config import get_logger

logger = get_logger(__name__)


class ParamsCheckProcess(BaseCheckProcess):
    """
    检查参数传递能力的流程
    """
    def __init__(self, client: OpenAI, model: str, params: dict):
        super().__init__(client, model)
        self.params = params

    @RetryDecorator(max_retries=MAX_RETRIES)
    def execute(self):
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "developer", "content": "You are a helpful assistant."},
                    {"role": "user", "content": "Hello!"}
                ],
                **self.params
            )
            logger.info(completion)
        except Exception as e:
            # 检查是否是模型不支持特定参数的错误
            error_msg = str(e).lower()
            if any(keyword in error_msg for keyword in [
                "not supported", "unsupported", "invalid_request_error", 
                "parameter", "temperature", "max_tokens", "model does not support"
            ]):
                logger.warning(f"模型不支持该参数配置: {e}")
                raise Exception(f"模型不支持该参数配置: {e}")
            else:
                logger.error(f"参数传递能力检查失败: {e}")
                raise