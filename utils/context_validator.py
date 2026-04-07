"""
上下文判断接口
用于判断AI回复是否正确结合了对话上下文
"""

from typing import List, Tuple
from openai import OpenAI


def validate_conversation_context(client: OpenAI,
                               conversation_pairs: List[Tuple[str, str]],
                               model: str = "gpt-4o-mini") -> bool:
    """
    验证对话上下文的连贯性
    
    Args:
        client: OpenAI客户端
        conversation_pairs: 问答对列表，格式为 [(用户问题1, AI回复1), (用户问题2, AI回复2), ...]
        model: 用于验证的模型
        
    Returns:
        True 表示符合上下文，False 表示不符合
    """
    try:
        # 构建对话内容
        conversation_text = ""
        for i, (user_question, ai_response) in enumerate(conversation_pairs, 1):
            conversation_text += f"用户{i}: {user_question}\n"
            conversation_text += f"AI{i}: {ai_response}\n\n"
        
        full_prompt = f"""
请判断以下对话的上下文连贯性：

对话内容：
{conversation_text}

评估标准：
1. AI的回复是否与用户问题相关？
2. 后续回复是否体现对之前对话内容的理解和记忆？
3. 对话是否保持逻辑一致性？
4. 整个对话是否自然连贯？

请只回答：true 或 false
"""
        
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": full_prompt}
            ],
            temperature=0.1,
            max_tokens=10
        )
        
        result = resp.choices[0].message.content.strip().lower()
        return result.lower() == "true"
        
    except Exception as e:
        print(f"Error in context validation: {e}")
        return False