import json
import os
from openai import OpenAI

from config.const import MAX_RETRIES
from utils.retry_decorator import RetryDecorator
from .base_check_process import BaseCheckProcess
from utils.logging_config import get_logger

logger = get_logger(__name__)


class ToolCallCheckProcess(BaseCheckProcess):
    """
    检查工具调用能力的流程
    """
    def __init__(self, client: OpenAI, model: str, location: str = "北京"):
        super().__init__(client, model)
        self.location = location

    @staticmethod
    def get_weather(location: str):
        return {
            "location": location,
            "temperature": "22°C",
            "status": "sunny"
        }

    @RetryDecorator(max_retries=MAX_RETRIES)
    def execute(self):
        try:
            tools = [
                {
                    "type": "function",
                    "function": {
                        "name": "get_weather",
                        "description": "Get current weather for a given city",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "location": {
                                    "type": "string",
                                    "description": "The city name"
                                }
                            },
                            "required": ["location"]
                        }
                    }
                }
            ]

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": f"帮我查一下{self.location}的天气？"}
                ],
                tools=tools,
                tool_choice="auto",
            )

            logger.info("模型响应（第一次）:")
            logger.info(response)

            choice = response.choices[0]
            finish_reason = choice.finish_reason

            if finish_reason != "tool_calls":
                logger.error("模型没有调用任何工具，测试失败")
                return

            tool_call = choice.message.tool_calls[0]
            tool_name = tool_call.function.name
            tool_args = json.loads(tool_call.function.arguments)

            logger.info(f"模型想调用工具: {tool_name}, 参数: {tool_args}")

            if tool_name == "get_weather":
                tool_result = self.get_weather(tool_args["location"])
            else:
                logger.error(f"未知工具: {tool_name}")
                return

            logger.info(f"工具执行结果: {tool_result}")

            final_response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": f"帮我查一下{self.location}的天气？"},
                    choice.message,
                    {"role": "tool", "tool_call_id": tool_call.id, "content": json.dumps(tool_result)}
                ],
            )
            logger.info(final_response.choices[0].message.content)
        except Exception as e:
            # 检查是否是模型不支持工具调用的错误
            error_msg = str(e).lower()
            if any(keyword in error_msg for keyword in [
                "not supported", "unsupported", "invalid_request_error", 
                "tool", "function", "model does not support", "tool_calls"
            ]):
                logger.warning(f"模型不支持工具调用功能: {e}")
                raise Exception(f"模型不支持工具调用功能: {e}")
            else:
                logger.error(f"工具调用能力检查失败: {e}")
                raise