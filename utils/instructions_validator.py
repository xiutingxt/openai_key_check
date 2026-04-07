"""
Instructions参数验证工具
用于验证模型是否正确遵循了instructions指令
"""

from typing import List
from openai import OpenAI


def validate_instruction_following(client: OpenAI,
                                 prompt: str,
                                 instruction: str,
                                 response: str,
                                 model: str = "gpt-4o-mini") -> bool:
    """
    使用LLM验证回复是否严格遵循了指令
    
    Args:
        client: OpenAI客户端
        prompt: 用户的问题
        instruction: 给模型的指令
        response: 模型的回复
        model: 用于验证的模型
        
    Returns:
        True 表示遵循了指令，False 表示未遵循
    """
    try:
        validation_prompt = f"""
请判断以下对话中，模型的回复是否严格遵循了给定的指令要求：

指令: {instruction}

用户问题: {prompt}

模型回复: {response}

评估标准：
1. 回复是否完全符合指令的要求？
2. 回复的格式、风格、内容是否都遵循了指令？
3. 是否有任何偏离指令的地方？

请只回答：true 或 false
"""
        
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": validation_prompt}
            ],
            temperature=0.1,
            max_tokens=10
        )
        
        result = resp.choices[0].message.content.strip().lower()
        return result.lower() == "true"
        
    except Exception as e:
        print(f"Error in instruction validation: {e}")
        return False
