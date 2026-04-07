from openai import OpenAI
from utils.logging_config import get_logger

logger = get_logger(__name__)


class BaseCheckProcess:
    """
    基础检查流程类，封装公共逻辑
    """
    def __init__(self, client: OpenAI, model: str):
        self.client = client
        self.model = model

    def execute(self):
        """
        执行检查流程
        """
        raise NotImplementedError("子类必须实现此方法")