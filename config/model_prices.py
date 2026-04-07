"""
模型价格配置

这个文件包含各种AI模型的每千token价格配置。
价格基于官方定价或实际使用经验。
"""

from typing import Dict

# ============================================================
# 模型价格配置（美元/千token）
# ============================================================

# OpenAI 模型价格
OPENAI_MODEL_PRICES: Dict[str, float] = {
    # GPT-4 系列
    "gpt-4": 0.03,          # 输入
    "gpt-4-32k": 0.06,      # 输入
    "gpt-4-turbo": 0.01,    # 输入
    "gpt-4o": 0.005,        # 输入
    "gpt-4o-mini": 0.0015,  # 输入
    
    # GPT-3.5 系列
    "gpt-3.5-turbo": 0.0015,     # 输入
    "gpt-3.5-turbo-16k": 0.003,  # 输入
    
    # 最新模型
    "gpt-4.1-mini": 0.003,       # 输入
    "gpt-4.1": 0.01,             # 输入
}

# 其他厂商模型价格（如有需要可以扩展）
OTHER_MODEL_PRICES: Dict[str, float] = {
    "claude-3-opus": 0.015,      # Anthropic
    "claude-3-sonnet": 0.003,    # Anthropic
    "claude-3-haiku": 0.00025,   # Anthropic
}

# 合并所有模型价格
MODEL_PRICES: Dict[str, float] = {
    **OPENAI_MODEL_PRICES,
    **OTHER_MODEL_PRICES,
    "default": 0.03  # 默认价格，用于未知模型
}

# ============================================================
# 价格获取函数
# ============================================================

def get_model_price(model_name: str, default_price: float = None) -> float:
    """
    获取模型价格
    
    Args:
        model_name: 模型名称
        default_price: 默认价格，如果为None则使用配置中的默认值
    
    Returns:
        每千token价格（美元）
    """
    if default_price is None:
        default_price = MODEL_PRICES["default"]
    
    return MODEL_PRICES.get(model_name, default_price)

def get_available_models() -> list:
    """获取所有可用的模型列表"""
    return list(MODEL_PRICES.keys())

def is_model_supported(model_name: str) -> bool:
    """检查模型是否被支持"""
    return model_name in MODEL_PRICES

# ============================================================
# 价格验证和工具函数
# ============================================================

def validate_model_price(model_name: str, price: float) -> bool:
    """验证模型价格是否合理"""
    if price < 0:
        return False
    
    # 可以根据需要添加更多验证逻辑
    return True

def estimate_cost(total_tokens: int, model_name: str) -> float:
    """估算总成本"""
    price_per_1k = get_model_price(model_name)
    return (total_tokens / 1000.0) * price_per_1k


if __name__ == "__main__":
    # 测试代码
    print("Available models:")
    for model in get_available_models():
        price = get_model_price(model)
        print(f"  {model}: ${price:.4f}/1k tokens")
    
    # 测试估算
    tokens = 5000
    model = "gpt-4.1-mini"
    cost = estimate_cost(tokens, model)
    print(f"\n{tokens} tokens with {model}: ${cost:.4f}")