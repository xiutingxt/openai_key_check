import os
from openai import OpenAI

from config.const import MAX_RETRIES
from utils.retry_decorator import RetryDecorator
from .base_check_process import BaseCheckProcess
from utils.logging_config import get_logger

logger = get_logger(__name__)


class McpCheckProcess(BaseCheckProcess):
    """
    检查 MCP 能力的流程
    """
    @RetryDecorator(max_retries=MAX_RETRIES)
    def execute(self):
        try:
            resp = self.client.responses.create(
                model=self.model,
                tools=[
                    {
                        "type": "mcp",
                        "server_label": "dmcp",
                        "server_description": "A Dungeons and Dragons MCP server to assist with dice rolling.",
                        "server_url": "https://dmcp-server.deno.dev/sse",
                        "require_approval": "never",
                    },
                ],
                input="Roll 2d4+1",
            )
            logger.info(resp.output_text)
        except Exception as e:
            # 检查是否是模型不支持MCP功能的错误
            error_msg = str(e).lower()
            if any(keyword in error_msg for keyword in [
                "not supported", "unsupported", "invalid_request_error", 
                "mcp", "model does not support", "tool", "server"
            ]):
                logger.warning(f"模型不支持MCP功能: {e}")
                raise Exception(f"模型不支持MCP功能: {e}")
            else:
                logger.error(f"MCP能力检查失败: {e}")
                raise