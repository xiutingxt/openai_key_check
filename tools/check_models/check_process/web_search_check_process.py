import os
from openai import OpenAI

from config.const import MAX_RETRIES
from utils.retry_decorator import RetryDecorator
from .base_check_process import BaseCheckProcess
from utils.logging_config import get_logger

logger = get_logger(__name__)


class WebSearchCheckProcess(BaseCheckProcess):
    """
    检查网页搜索能力的流程
    """
    @RetryDecorator(max_retries=MAX_RETRIES)
    def execute(self):
        try:
            response = self.client.responses.create(
                model=self.model,
                tools=[{"type": "web_search"}],
                input="What was a positive news story from today?"
            )
            logger.info(response.output_text)
        except Exception as e:
            # 检查是否是模型不支持网页搜索的错误
            error_msg = str(e).lower()
            if any(keyword in error_msg for keyword in [
                "not supported", "unsupported", "invalid_request_error", 
                "web", "search", "browser", "model does not support"
            ]):
                logger.warning(f"模型不支持网页搜索功能: {e}")
                raise Exception(f"模型不支持网页搜索功能: {e}")
            else:
                logger.error(f"网页搜索能力检查失败: {e}")
                raise