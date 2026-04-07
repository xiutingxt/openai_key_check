import os
from openai import OpenAI

from config.const import MAX_RETRIES, Prompts
from utils.retry_decorator import RetryDecorator
from .base_check_process import BaseCheckProcess
from utils.logging_config import get_logger

logger = get_logger(__name__)


class CodeInterpreterCheckProcess(BaseCheckProcess):
    """
    检查代码解释器能力的流程
    """
    @RetryDecorator(max_retries=MAX_RETRIES)
    def execute(self):
        try:
            resp = self.client.responses.create(
                model=self.model,
                tools=[{"type": "code_interpreter", "container": {"type": "auto"}}],
                instructions=Prompts.CODE_INTERPRETER_INSTRUCTIONS,
                input=Prompts.CODE_INTERPRETER_INPUT,
            )
            logger.info(resp.output)
        except Exception as e:
            # 检查是否是模型不支持代码解释器的错误
            error_msg = str(e).lower()
            if any(keyword in error_msg for keyword in [
                "not supported", "unsupported", "invalid_request_error", 
                "code", "interpreter", "python", "model does not support"
            ]):
                logger.warning(f"模型不支持代码解释器功能: {e}")
                raise Exception(f"模型不支持代码解释器功能: {e}")
            else:
                logger.error(f"代码解释器能力检查失败: {e}")
                raise