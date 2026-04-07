"""
Responses API高级参数检查器 - 兼容BaseCheckProcess
"""

import base64
import json
import mimetypes
import os
from typing import Dict, Any
from openai import OpenAI
from .base import ParameterChecker, ParameterCheckerWithService
from config.const import Prompts
from utils.logging_config import get_logger

logger = get_logger(__name__)


class MaxToolCallsChecker(ParameterCheckerWithService):
    """max_tool_calls参数检查器"""
    
    def check(self, model: str, max_tool_calls: int = 1) -> bool:
        """检查max_tool_calls参数是否有效"""
        try:
            response = self.service.create_response(
                model,
                Prompts.TOOL_CALL_SEQUENCE,
                max_output_tokens=500,
                max_tool_calls=max_tool_calls,
                tools=[
                    {
                        "type": "function",
                        "name": "echo_tool",
                        "description": "返回输入内容",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "text": {"type": "string"}
                            },
                            "required": ["text"]
                        }
                    }
                ]
            )

            # 输出工具调用情况
            tool_calls = []
            for segment in response.output:
                if segment.type == "function_call":
                    tool_calls.append({
                        "id": segment.id,
                        "name": segment.name,
                        "arguments": segment.arguments,
                        "status": segment.status
                    })

            logger.info(f"模型实际调用了 {len(tool_calls)} 次工具（max_tool_calls={max_tool_calls}）")
            for i, call in enumerate(tool_calls, 1):
                logger.info(f"  [{i}] id={call['id']}, name={call['name']}, arguments={call['arguments']}, status={call['status']}")
            
            is_valid = len(tool_calls) <= max_tool_calls
            logger.info(f'param max_tool_calls is {"valid" if is_valid else "invalid"}')
            return is_valid
        except Exception as e:
            logger.error(f'Error checking max_tool_calls: {e}')
            return False


class PromptCacheKeyChecker(ParameterChecker):
    """prompt_cache_key参数检查器"""
    
    def check(self, model: str) -> bool:
        """检查prompt_cache_key参数是否有效"""
        try:
            messages = [
                {"role": "system", "content": Prompts.CHECK_PROMPT_LOOONG},
                {"role": "user", "content": Prompts.QUANTUM_TUNNELING}
            ]

            response = self.service.create_response(
                model, messages,
                prompt_cache_key="quantum-expert-v1",
                prompt_cache_retention="24h",
            )

            logger.info("Prompt tokens: %s", response.usage.input_tokens)
            logger.info("Cached tokens: %s", response.usage.input_tokens_details.cached_tokens)
            logger.info('-'*50)

            messages = [
                {"role": "system", "content": Prompts.CHECK_PROMPT_LOOONG},
                {"role": "user", "content": Prompts.QUANTUM_ENTANGLEMENT}
            ]

            response = self.service.create_response(
                model, messages,
                prompt_cache_key="quantum-expert-v1",
            )

            logger.info("Prompt tokens: %s", response.usage.input_tokens)
            logger.info("Cached tokens: %s", response.usage.input_tokens_details.cached_tokens)
            
            is_valid = response.usage.input_tokens_details.cached_tokens > 0
            logger.info(f'param prompt_cache_key is {"valid" if is_valid else "invalid"}')
            return is_valid
        except Exception as e:
            logger.error(f'Error checking prompt_cache_key: {e}')
            return False

class IncludeChecker(ParameterCheckerWithService):
    """include参数检查器 - 基于官方文档支持值验证"""

    # 官方文档支持的 include 值
    SUPPORTED_INCLUDES = {
        "web_search_call.action.sources",
        "code_interpreter_call.outputs",
        "computer_call_output.output.image_url",
        "file_search_call.results",
        "message.input_image.image_url",
        "message.output_text.logprobs",
        "reasoning.encrypted_content",
    }

    def __init__(self, client: OpenAI):
        super().__init__(client)
        self.image_path = 'C:\\Users\\xuxiu\\PycharmProjects\\openai_key_check\\assets\\test.png'

    def _validate_image_path(self, file_path: str) -> bool:
        return os.path.exists(file_path) and os.path.isfile(file_path)

    def _to_data_url_from_file(self, file_path: str) -> str:
        if not self._validate_image_path(file_path):
            raise FileNotFoundError(f"Image file not found: {file_path}")
        mime, _ = mimetypes.guess_type(file_path)
        mime = mime or "image/png"
        with open(file_path, "rb") as f:
            data = f.read()
        b64 = base64.b64encode(data).decode("utf-8")
        return f"data:{mime};base64,{b64}"

    def _validate_include_values(self, include: list[str]) -> bool:
        """检查 include 参数值是否在官方支持范围内"""
        invalid = [v for v in include if v not in self.SUPPORTED_INCLUDES]
        if invalid:
            logger.warning(f"Invalid include values: {invalid}")
            return False
        return True

    def check(self, model: str, include=None, image: bool = False) -> bool:
        """检查 include 参数是否有效"""
        try:
            # 默认选择全部官方支持的 include 参数
            if include is None:
                include = list(self.SUPPORTED_INCLUDES)
                logger.info(f"Auto-selected include parameters: {include}")

            # 确保 include 是列表或字符串
            if isinstance(include, str):
                include = [include]
            elif not isinstance(include, list):
                raise ValueError("Include parameter must be a list or string")

            # 校验 include 参数值
            if not self._validate_include_values(include):
                return False

            # 构造输入数据
            if image:
                try:
                    data_url = self._to_data_url_from_file(self.image_path)
                except FileNotFoundError:
                    logger.warning(f"Image file not found at {self.image_path}")
                    return False

                input_data = [
                    {
                        "role": "user",
                        "content": [
                            {"type": "input_text", "text": "What's in this image?"},
                            {"type": "input_image", "image_url": data_url},
                        ],
                    }
                ]
            else:
                input_data = Prompts.GREETING

            # 调用服务
            resp = self.service.create_response(model, input_data, include=include)
            response_data = resp.model_dump()

            # 检查返回中是否包含请求的字段
            missing_fields = [f for f in include if f not in str(response_data)]
            if missing_fields:
                logger.warning(f"Some requested fields not found in response: {missing_fields}")
                return False

            logger.info("Include parameters validated successfully")
            return True

        except Exception as e:
            logger.error(f"Error checking include: {e}")
            return False
