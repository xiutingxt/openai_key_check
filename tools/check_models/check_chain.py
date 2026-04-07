from typing import List

from models.models import CheckResult, CheckStatus
from tools.check_models.check_process import BaseCheckProcess
from utils.logging_config import get_logger

logger = get_logger(__name__)


class CheckChain:
    """
    检查流程链，支持按顺序执行多个检查流程并返回结果
    """
    def __init__(self, client, model):
        self.client = client
        self.model = model
        self.checks: List[BaseCheckProcess] = []

    def add_check(self, check_class, *args, **kwargs):
        """
        添加检查流程
        :param check_class: 检查流程类
        :param args: 检查流程类的初始化参数
        :param kwargs: 检查流程类的初始化关键字参数
        """
        check = check_class(self.client, self.model, *args, **kwargs)
        self.checks.append(check)
        return self  # 支持链式调用

    def execute(self) -> List[CheckResult]:
        """
        执行所有检查流程并返回结果列表
        :return: 检查结果列表
        """
        results = []
        
        for check in self.checks:
            check_name = check.__class__.__name__
            logger.info(f"=== 开始执行 {check_name} ===")
            
            try:
                check.execute()
                logger.info(f"{check_name} 检查通过")
                
                # 创建成功的结果
                result = CheckResult(
                    check_name=check_name,
                    model=self.model,
                    status=CheckStatus.SUCCESS,
                )
                
            except Exception as e:
                logger.error(f"{check_name} 检查失败: {e}")
                
                # 创建失败的结果
                result = CheckResult(
                    check_name=check_name,
                    model=self.model,
                    status=CheckStatus.FAILED,
                    error=str(e)
                )
            
            results.append(result)
        
        return results
