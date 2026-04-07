"""
参数检查链 - 统一管理所有参数检查流程
"""

from typing import List
from openai import OpenAI

from models.models import CheckResult, CheckStatus
from tools.check_models.check_process import BaseCheckProcess
from utils.logging_config import get_logger

logger = get_logger(__name__)


class ParameterCheckChain:
    """
    参数检查流程链，支持按顺序执行多个参数检查流程
    """
    def __init__(self, client: OpenAI, model: str):
        self.client = client
        self.model = model
        self.checks: List[BaseCheckProcess] = []

    def add_check(self, check_class, *args, **kwargs):
        """
        添加参数检查流程
        :param check_class: 参数检查流程类
        :param args: 检查流程类的初始化参数
        :param kwargs: 检查流程类的初始化关键字参数
        """
        check = check_class(self.client, self.model, *args, **kwargs)
        self.checks.append(check)
        return self  # 支持链式调用

    def execute(self) -> List[CheckResult]:
        """
        执行所有参数检查流程并返回结果列表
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


# 便捷函数
def create_chat_completion_check_chain(client: OpenAI, model: str) -> ParameterCheckChain:
    """创建ChatCompletion参数检查链"""
    from tools.check_models.check_params_chat import (
        LogProbsChecker,
        FrequencyPenaltyChecker,
        TokenLimitChecker,
        MultiResponseChecker,
        ReasoningEffortChecker,
        ResponseFormatChecker,
        ServiceTierChecker,
        StreamChecker,
        TemperatureChecker,
        TopPChecker,
        VerbosityChecker
    )
    
    chain = ParameterCheckChain(client, model)
    (
        chain
        .add_check(LogProbsChecker)
        .add_check(FrequencyPenaltyChecker)
        .add_check(TokenLimitChecker)
        .add_check(MultiResponseChecker)
        .add_check(ReasoningEffortChecker)
        .add_check(ResponseFormatChecker)
        .add_check(ServiceTierChecker)
        .add_check(StreamChecker)
        .add_check(TemperatureChecker)
        .add_check(TopPChecker)
        .add_check(VerbosityChecker)
    )
    return chain


def create_responses_check_chain(client: OpenAI, model: str) -> ParameterCheckChain:
    """创建Responses API参数检查链"""
    from tools.check_models.check_param_responses import (
        BackgroundChecker,
        ConversationChecker,
        InstructionsChecker,
        MaxOutputTokensChecker,
        MaxToolCallsChecker,
        PreviousResponseIdChecker,
        PromptCacheKeyChecker,
        SummaryChecker,
        TemperatureChecker,
        TopLogProbsChecker,
        TopPChecker,
        IncludeChecker
    )
    
    chain = ParameterCheckChain(client, model)
    (
        chain
        .add_check(BackgroundChecker)
        .add_check(ConversationChecker)
        .add_check(InstructionsChecker)
        .add_check(MaxOutputTokensChecker)
        .add_check(MaxToolCallsChecker)
        .add_check(PreviousResponseIdChecker)
        .add_check(PromptCacheKeyChecker)
        .add_check(SummaryChecker)
        .add_check(TemperatureChecker)
        .add_check(TopLogProbsChecker)
        .add_check(TopPChecker)
        .add_check(IncludeChecker)
    )
    return chain


if __name__ == "__main__":
    # 测试参数检查链
    from factories.client_manager import get_default_client
    
    client = get_default_client()
    model = "gpt-5"
    
    # 测试ChatCompletion参数检查链
    print("=== 测试ChatCompletion参数检查链 ===")
    chat_chain = create_chat_completion_check_chain(client, model)
    chat_results = chat_chain.execute()
    
    # 测试Responses参数检查链
    print("\n=== 测试Responses参数检查链 ===")
    responses_chain = create_responses_check_chain(client, model)
    responses_results = responses_chain.execute()
    
    # 输出汇总结果
    print(f"\nChatCompletion检查结果: {len([r for r in chat_results if r.status == CheckStatus.SUCCESS])}/{len(chat_results)} 通过")
    print(f"Responses检查结果: {len([r for r in responses_results if r.status == CheckStatus.SUCCESS])}/{len(responses_results)} 通过")