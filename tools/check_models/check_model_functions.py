import os
from openai import OpenAI

from tools.check_models.check_process import (
    ReasoningCheckProcess,
    ImageInputCheckProcess,
    McpCheckProcess,
    ToolCallCheckProcess,
    WebSearchCheckProcess,
    CodeInterpreterCheckProcess,
    ParamsCheckProcess
)
from tools.check_models.check_chain import CheckChain
from utils.logging_config import get_logger

logger = get_logger(__name__)


def check_model_functions(client, model):
    """
    主函数，用于执行检查流程
    """

    logger.info(f"开始检查模型 {model} 的功能支持情况...")
    logger.info("=" * 50)

    # 使用 CheckChain 执行检查流程
    chain = CheckChain(client, model)
    (
        chain
        .add_check(ReasoningCheckProcess)
        .add_check(ImageInputCheckProcess)
        .add_check(McpCheckProcess)
        .add_check(ToolCallCheckProcess, location="上海")
        .add_check(WebSearchCheckProcess)
        .add_check(CodeInterpreterCheckProcess)
        .add_check(ParamsCheckProcess, params={"temperature": 1, "max_tokens": 100})
        .execute()
    )

    logger.info("=" * 50)
    logger.info("检查完成！")
    logger.info("注意：某些功能检查失败可能是因为模型不支持该功能，这是正常情况。")


if __name__ == "__main__":
    # 初始化 OpenAI 客户端
    from factories.client_manager import get_default_client
    client = get_default_client()
    model = "gpt-5"  # 替换为实际使用的模型名称
    check_model_functions(client, model)
