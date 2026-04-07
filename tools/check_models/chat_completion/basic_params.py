"""
ChatCompletion API基础参数检查器
"""

from typing import Dict, Any
from openai import OpenAI
from config.const import Prompts, DEFAULT_COUNT
from utils.text_similarity import calculate_text_similarity
from tools.check_models.check_process import BaseCheckProcess
from utils.logging_config import get_logger
from .base import ChatCompletionService

logger = get_logger(__name__)


class LogProbsChecker(BaseCheckProcess):
    """logprobs参数检查器"""
    
    def __init__(self, client: OpenAI, model: str):
        super().__init__(client, model)
        self.service = ChatCompletionService(client)
    
    def execute(self):
        """检查logprobs参数是否有效"""
        try:
            completion = self.service.create_completion(
                self.model, Prompts.GREETING, logprobs=True, top_logprobs=2
            )
            logger.info('logprobs response received')
            
            is_valid = True if completion.choices[0].logprobs else False
            logger.info(f'logprobs and top_logprobs are {"valid" if is_valid else "invalid"}')
            
            if not is_valid:
                raise Exception("logprobs参数检查失败")
        except Exception as e:
            logger.error(f'Error checking logprobs: {e}')
            raise


class TemperatureChecker(BaseCheckProcess):
    """temperature参数检查器"""
    
    def __init__(self, client: OpenAI, model: str):
        super().__init__(client, model)
        self.service = ChatCompletionService(client)
    
    def _run_test(self, temperature: float) -> str:
        """运行单次测试，返回生成内容"""
        completion = self.service.create_completion(
            self.model, Prompts.MORNING_POEM, temperature=temperature
        )
        logger.info(f'temperature is {temperature}')
        content = completion.choices[0].message.content
        logger.info(f'content preview: {content[:50]}...')
        return content
    
    def execute(self):
        """检查temperature参数是否有效"""
        try:
            temperature_0 = [self._run_test(0) for _ in range(DEFAULT_COUNT)]
            temperature_1 = [self._run_test(1) for _ in range(DEFAULT_COUNT)]
            
            # 检查temperature=0时的结果是否相似
            similarity_0 = calculate_text_similarity(temperature_0, self.client)
            logger.info(f'temperature=0 similarity: {similarity_0:.2f}')
            
            # 检查temperature=1时的结果是否不同
            similarity_1 = calculate_text_similarity(temperature_1, self.client)
            logger.info(f'temperature=1 similarity: {similarity_1:.2f}')
            
            is_valid = similarity_0 > similarity_1
            
            if is_valid:
                logger.info('param temperature is valid (parameter accepted)')
            else:
                logger.info('param temperature is invalid (unexpected behavior)')
            
            if not is_valid:
                raise Exception("temperature参数检查失败")
        except Exception as e:
            logger.error(f'param temperature is invalid: {e}')
            raise


class TopPChecker(BaseCheckProcess):
    """top_p参数检查器"""
    
    def __init__(self, client: OpenAI, model: str):
        super().__init__(client, model)
        self.service = ChatCompletionService(client)
    
    def _run_test(self, top_p: float) -> str:
        """运行单次测试，返回生成内容"""
        completion = self.service.create_completion(
            self.model, Prompts.MORNING_POEM, top_p=top_p
        )
        logger.info(f'top_p is {top_p}')
        content = completion.choices[0].message.content
        logger.info(f'content preview: {content[:50]}...')
        return content
    
    def execute(self):
        """检查top_p参数是否有效"""
        try:
            top_p0 = [self._run_test(0) for _ in range(DEFAULT_COUNT)]
            top_p1 = [self._run_test(1) for _ in range(DEFAULT_COUNT)]
            similarity_0 = calculate_text_similarity(top_p0, self.client)
            logger.info(f'top_p=0 similarity: {similarity_0:.2f}')
            similarity_1 = calculate_text_similarity(top_p1, self.client)
            logger.info(f'top_p=1 similarity: {similarity_1:.2f}')
            is_valid = similarity_0 > similarity_1
            if is_valid:
                logger.info('param top_p is valid')
            else:
                logger.info('param top_p is invalid')
            
            if not is_valid:
                raise Exception("top_p参数检查失败")
        except Exception as e:
            logger.error(f'param top_p is invalid: {e}')
            raise


class FrequencyPenaltyChecker(BaseCheckProcess):
    """frequency_penalty参数检查器"""
    
    def __init__(self, client: OpenAI, model: str):
        super().__init__(client, model)
        self.service = ChatCompletionService(client)
    
    def _run_test(self, frequency_penalty: float) -> int:
        """运行单次测试，返回关键词出现次数"""
        completion = self.service.create_completion(
            self.model, Prompts.APPLE_REPEAT, frequency_penalty=frequency_penalty
        )
        text = completion.choices[0].message.content
        count = text.count("苹果")
        logger.info(f'frequency_penalty is {frequency_penalty}, count is {count}')
        return count
    
    def execute(self):
        """检查frequency_penalty参数是否有效"""
        try:
            # 测试frequency_penalty=0的情况
            counts_0 = [self._run_test(0) for _ in range(DEFAULT_COUNT)]
            
            # 测试frequency_penalty=2的情况
            counts_2 = [self._run_test(2) for _ in range(DEFAULT_COUNT)]
            
            is_valid = sum(counts_0) > sum(counts_2)
            logger.info(f'param frequency_penalty is {"valid" if is_valid else "invalid"}')
            
            if not is_valid:
                raise Exception("frequency_penalty参数检查失败")
        except Exception as e:
            logger.error(f'Error checking frequency_penalty: {e}')
            raise