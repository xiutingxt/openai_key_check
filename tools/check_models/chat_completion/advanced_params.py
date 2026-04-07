"""
ChatCompletion API高级参数检查器
"""

import json
from typing import Dict, Any
from openai import OpenAI
from config.const import Prompts, DEFAULT_COUNT
from tools.check_models.check_process import BaseCheckProcess
from utils.logging_config import get_logger
from .base import ChatCompletionService

logger = get_logger(__name__)


class MultiResponseChecker(BaseCheckProcess):
    """多响应参数检查器"""
    
    def __init__(self, client: OpenAI, model: str):
        super().__init__(client, model)
        self.service = ChatCompletionService(client)
    
    def _check_n(self, n: int = 3) -> bool:
        """检查n参数"""
        try:
            completion = self.service.create_completion(self.model, Prompts.GREETING, n=n)
            logger.info(f'n is {n}')
            count = 0
            for choice in completion.choices:
                count += 1
                logger.info(f"Choice {count}: {choice.message.content[:50]}...")
            
            is_valid = count == n
            logger.info(f'param n is {"valid" if is_valid else "invalid"}')
            return is_valid
        except Exception as e:
            logger.error(f'Error checking n parameter: {e}')
            return False
    
    def execute(self):
        """检查多响应参数"""
        try:
            is_valid = self._check_n()
            
            if not is_valid:
                raise Exception("多响应参数检查失败")
        except Exception as e:
            logger.error(f'Error checking multi-response: {e}')
            raise


class ReasoningEffortChecker(BaseCheckProcess):
    """reasoning_effort参数检查器"""
    
    def __init__(self, client: OpenAI, model: str):
        super().__init__(client, model)
        self.service = ChatCompletionService(client)
    
    def _run_test(self, reasoning_effort: str) -> int:
        """运行单次测试，返回reasoning tokens数量"""
        try:
            completion = self.service.create_completion(
                self.model, Prompts.AI_INTRO, reasoning_effort=reasoning_effort
            )
            logger.info(f'reasoning_effort is {reasoning_effort}')
            
            # 安全访问reasoning_tokens
            reasoning_tokens = 0
            if (hasattr(completion, 'usage') and
                hasattr(completion.usage, 'completion_tokens_details') and
                hasattr(completion.usage.completion_tokens_details, 'reasoning_tokens')):
                reasoning_tokens = completion.usage.completion_tokens_details.reasoning_tokens

            logger.info(f'reasoning_tokens: {reasoning_tokens}')
            return reasoning_tokens
        except Exception as e:
            logger.error(f'Error testing reasoning_effort {reasoning_effort}: {e}')
            return 0
    
    def execute(self):
        """检查reasoning_effort参数是否有效"""
        try:
            # 测试不同级别的reasoning_effort
            tokens_high = [self._run_test('high') for _ in range(DEFAULT_COUNT)]
            tokens_medium = [self._run_test('medium') for _ in range(DEFAULT_COUNT)]
            tokens_low = [self._run_test('low') for _ in range(DEFAULT_COUNT)]
            
            avg_high = sum(tokens_high) / len(tokens_high) if tokens_high else 0
            avg_medium = sum(tokens_medium) / len(tokens_medium) if tokens_medium else 0
            avg_low = sum(tokens_low) / len(tokens_low) if tokens_low else 0
            
            is_valid = (avg_high > avg_medium > avg_low)
            logger.info(f'param reasoning_effort is {"valid" if is_valid else "invalid"}')
            
            if not is_valid:
                raise Exception("reasoning_effort参数检查失败")
        except Exception as e:
            logger.error(f'Error checking reasoning_effort: {e}')
            raise


class ResponseFormatChecker(BaseCheckProcess):
    """response_format参数检查器"""
    
    def __init__(self, client: OpenAI, model: str):
        super().__init__(client, model)
        self.service = ChatCompletionService(client)
    
    def execute(self):
        """检查response_format参数是否有效"""
        try:
            completion = self.service.create_completion(
                self.model, Prompts.USER_INFO, response_format={'type': 'json_object'}
            )
            content = completion.choices[0].message.content
            logger.info(f'response_format content: {content[:100]}...')
            
            json.loads(content)
            logger.info('param response_format is valid')
        except Exception as e:
            logger.error(f'param response_format is invalid: {e}')
            raise Exception("response_format参数检查失败")


class ServiceTierChecker(BaseCheckProcess):
    """service_tier参数检查器"""
    
    def __init__(self, client: OpenAI, model: str):
        super().__init__(client, model)
        self.service = ChatCompletionService(client)
    
    def execute(self):
        """检查service_tier参数是否有效"""
        try:
            service_tier = 'priority'
            completion = self.service.create_completion(
                self.model, Prompts.GREETING, service_tier=service_tier
            )
            logger.info(f'service_tier is {service_tier}')
            
            # 安全访问service_tier属性
            returned_service_tier = getattr(completion, 'service_tier', None)
            logger.info(f'returned service_tier: {returned_service_tier}')
            
            is_valid = True if returned_service_tier == service_tier else False
            logger.info(f'param service_tier is {"valid" if is_valid else "invalid"}')
            
            if not is_valid:
                raise Exception("service_tier参数检查失败")
        except Exception as e:
            logger.error(f'Error checking service_tier: {e}')
            raise


class StreamChecker(BaseCheckProcess):
    """stream参数检查器"""
    
    def __init__(self, client: OpenAI, model: str):
        super().__init__(client, model)
        self.service = ChatCompletionService(client)
    
    def execute(self):
        """检查stream参数是否有效"""
        try:
            completion = self.service.create_completion(
                self.model, Prompts.GREETING, stream=True, stream_options={'include_usage': True}
            )
            
            chunk_count = 0
            content_received = False
            
            for chunk in completion:
                chunk_count += 1
                if hasattr(chunk, 'choices') and chunk.choices:
                    if hasattr(chunk.choices[0], 'delta') and hasattr(chunk.choices[0].delta, 'content'):
                        if chunk.choices[0].delta.content:
                            content_received = True
                
                # 限制输出数量
                if chunk_count <= 3:
                    logger.info(f"Chunk {chunk_count}: {chunk}")
                elif chunk_count == 4:
                    logger.info("... (suppressing further chunk output)")
                
                # 限制最大chunk数量
                if chunk_count > 20:
                    break
            
            is_valid = chunk_count > 0 and content_received
            logger.info(f'param stream is {"valid" if is_valid else "invalid"}')
            logger.info(f'received {chunk_count} chunks, content: {content_received}')
            
            if not is_valid:
                raise Exception("stream参数检查失败")
        except Exception as e:
            logger.error(f'Error checking stream: {e}')
            raise


class VerbosityChecker(BaseCheckProcess):
    """verbosity参数检查器"""
    
    def __init__(self, client: OpenAI, model: str):
        super().__init__(client, model)
        self.service = ChatCompletionService(client)
    
    def _run_test(self, verbosity: str) -> str:
        """运行单次测试，返回生成内容"""
        try:
            completion = self.service.create_completion(
                self.model, Prompts.AI_INTRO, verbosity=verbosity
            )
            logger.info(f'verbosity is {verbosity}')
            content = completion.choices[0].message.content
            logger.info(f'content preview: {content[:50]}...')
            return content
        except Exception as e:
            logger.error(f'Error testing verbosity {verbosity}: {e}')
            return ""
    
    def execute(self):
        """检查verbosity参数是否有效"""
        try:
            verbosity_low = [self._run_test('low') for _ in range(DEFAULT_COUNT)]
            verbosity_high = [self._run_test('high') for _ in range(DEFAULT_COUNT)]

            verbosity_low_count = [len(content) for content in verbosity_low]
            verbosity_high_count = [len(content) for content in verbosity_high]

            is_valid = sum(verbosity_low_count) < sum(verbosity_high_count)
            
            logger.info(f'param verbosity is {"valid" if is_valid else "invalid"}')
            
            if not is_valid:
                raise Exception("verbosity参数检查失败")
        except Exception as e:
            logger.error(f'Error checking verbosity: {e}')
            raise