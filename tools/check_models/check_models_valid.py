import os
import time
from abc import ABC
from typing import List, Dict, Callable
from openai import OpenAI, BadRequestError

from models import ModelCheckResult, ModelCheckStatus
from utils.client import chat_create, responses_create, embeddings_create, audio_speech_create, \
    audio_transcriptions_create
from utils.logger import default_logger


class ModelChecker(ABC):
    """模型检查器抽象基类"""
    
    def __init__(self, name: str, check_function: Callable):
        self.name = name
        self.check_function = check_function
    
    def check(self, client: OpenAI, model: str) -> ModelCheckResult:
        """检查单个模型"""
        try:
            start_time = time.time()
            self.check_function(client, model)
            response_time = round((time.time() - start_time) * 1000, 2)
            return ModelCheckResult(
                model=model,
                status=ModelCheckStatus.SUCCESS,
                check_type=self.name,
                response_time=response_time,
            )
        except BadRequestError as e:
            return ModelCheckResult(
                model=model,
                status=ModelCheckStatus.FAILED,
                check_type=self.name,
                error=str(e),
                response_time=response_time,
            )
        except Exception as e:
            return ModelCheckResult(
                model=model,
                status=ModelCheckStatus.FAILED,
                check_type=self.name,
                error=f"Unexpected error: {repr(e)}",
                response_time=response_time,
            )


class ModelValidator:
    """模型验证器主类"""
    
    def __init__(self):
        self.checkers = [
            ModelChecker("chat", chat_create),
            ModelChecker("responses", responses_create),
            ModelChecker("embeddings", embeddings_create),
            ModelChecker("audio_speech", audio_speech_create),
            ModelChecker("audio_transcription", audio_transcriptions_create),
        ]
    
    def validate_models(self, model_list: List[str], client: OpenAI, logger=None) -> Dict[str, List[ModelCheckResult]]:
        """
        验证模型列表，按检查类型分组返回结果
        
        :param model_list: 待检查的模型列表
        :param client: OpenAI客户端
        :param logger: 日志记录器，默认使用default_logger
        :return: 按检查类型分组的检查结果
        """
        if logger is None:
            logger = default_logger
            
        logger.log_check_start(len(model_list))
        results = {checker.name: [] for checker in self.checkers}
        
        # 第一轮：chat检查
        failed_models = []
        for model in model_list:
            result = self.checkers[0].check(client, model)
            results[self.checkers[0].name].append(result)
            logger.log_check_result(result)
            
            if result.status == ModelCheckStatus.FAILED:
                failed_models.append(model)
        
        # 后续检查：只对前一轮失败的模型进行检查
        current_failed_models = failed_models
        
        for checker in self.checkers[1:]:
            next_failed_models = []
            
            for model in current_failed_models:
                result = checker.check(client, model)
                results[checker.name].append(result)
                logger.log_check_result(result)
                
                if not result.is_valid:
                    next_failed_models.append(model)
            
            current_failed_models = next_failed_models
        
        # 记录总结
        logger.log_summary(results)
        logger.log_check_type_summary(results)
        
        return results


def check_models(model_list: list, client: OpenAI, logger=None):
    """
    检查所有模型是否可用。依次调用以下方法进行验证：
        1. chat.completions
        2. responses
        3. embeddings（如text-embedding-ada-002）
        4. audio.speech（如tts-1）
        5. audio.transcriptions（如whisper-1）
    
    :param model_list: 待检查的模型列表
    :param client: OpenAI客户端
    :param logger: 日志记录器，默认使用default_logger
    :return: 检查结果字典
    """
    validator = ModelValidator()
    return validator.validate_models(model_list, client, logger)

if __name__ == "__main__":
    model_list = ['gemini-3-pro-image-preview', 'gemini-2.5-flash-image-hd', 'dall-e-1']
    # 初始化 OpenAI 客户端
    from factories.client_manager import get_default_client
    client = get_default_client()
    check_models(model_list, client)
