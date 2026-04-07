import logging
import os
from openai import APITimeoutError, APIConnectionError
import requests

from config.const import MAX_RETRIES

# 配置日志
log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO'),
    format=log_format
)
logger = logging.getLogger(__name__)


class RetryDecorator:
    """
    重试装饰器类，用于封装重试逻辑
    """
    def __init__(self, max_retries=MAX_RETRIES, retry_exceptions=None):
        self.max_retries = max_retries
        self.retry_exceptions = retry_exceptions or (
            APITimeoutError, APIConnectionError, requests.exceptions.Timeout
        )
    
    def __call__(self, func):
        def wrapper(instance, *args, **kwargs):
            for attempt in range(self.max_retries):
                try:
                    return func(instance, *args, **kwargs)
                except Exception as e:
                    # 只对特定异常进行重试
                    if not isinstance(e, self.retry_exceptions):
                        logger.error(f"非重试异常 (模型: {getattr(instance, 'model', 'unknown')}): {e}")
                        raise
                    
                    if attempt == self.max_retries - 1:
                        logger.error(f"重试次数已达上限 (模型: {getattr(instance, 'model', 'unknown')}): {e}")
                        raise
                    
                    logger.warning(f"第 {attempt + 1} 次重试 (模型: {getattr(instance, 'model', 'unknown')}): {e}")
        return wrapper