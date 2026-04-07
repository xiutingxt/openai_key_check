"""
文本相似度计算工具模块
使用GPT模型计算语义相似度
"""

import os
from openai import OpenAI


def calculate_gpt_similarity(text1: str, text2: str, client: OpenAI, model: str = 'gpt-3.5-turbo') -> float:
    """
    使用GPT模型计算两个文本的语义相似度
    
    Args:
        text1: 第一个文本
        text2: 第二个文本
        model: 使用的GPT模型，默认为'gpt-4o'
        
    Returns:
        float: 相似度值，范围[0, 1]，1表示完全相同，0表示完全不同
        
    Raises:
        Exception: 当API调用失败时
    """
    if not text1 or not text2:
        return 0.0

    prompt = f"""请分析以下两个文本的语义相似度，并给出一个0到1之间的数值评分：

文本1: {text1}

文本2: {text2}

评分标准：
- 1.0: 完全相同，语义和表达完全一致
- 0.8-0.9: 非常相似，核心意思相同，表达方式略有差异
- 0.6-0.7: 比较相似，主要意思相同，但有关键差异
- 0.4-0.5: 部分相似，有一些共同点但差异较大
- 0.2-0.3: 略有相似，只有少量共同元素
- 0.0-0.1: 完全不同，语义和表达都无关联

请只返回一个数字（0到1之间的小数），不要包含任何其他文字。"""

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "你是一个专业的文本相似度分析专家，擅长评估文本之间的语义相似度。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
            max_tokens=10
        )
        
        similarity_text = response.choices[0].message.content.strip()
        similarity = float(similarity_text)
        
        # 确保返回值在0-1范围内
        return max(0.0, min(1.0, similarity))
        
    except Exception as e:
        print(f"GPT相似度计算失败: {e}")
        # 如果GPT调用失败，返回0.0
        return 0.0


def calculate_list_similarity(text_list: list, client: OpenAI, model: str = 'gpt-3.5-turbo') -> dict:
    """
    计算文本列表中所有文本之间的相似度矩阵
    
    Args:
        text_list: 文本列表，包含多个待比较的文本
        client: OpenAI客户端对象
        model: 使用的GPT模型，默认为'gpt-4o'
        
    Returns:
        dict: 相似度矩阵，格式为 {(i, j): similarity}，其中i和j是文本索引
        
    Raises:
        ValueError: 当文本列表为空或只有一个元素时
        Exception: 当API调用失败时
    """
    if not text_list or len(text_list) < 2:
        raise ValueError("文本列表至少需要包含2个文本才能计算相似度")
    
    # 过滤掉空文本
    valid_texts = [text for text in text_list if text and text.strip()]
    if len(valid_texts) < 2:
        raise ValueError("有效文本数量不足，至少需要2个非空文本")
    
    similarity_matrix = {}
    n = len(valid_texts)
    
    # 计算所有文本对之间的相似度
    for i in range(n):
        for j in range(i + 1, n):
            similarity = calculate_gpt_similarity(valid_texts[i], valid_texts[j], client, model)
            similarity_matrix[(i, j)] = similarity
            # 对称矩阵，同时存储(j, i)
            similarity_matrix[(j, i)] = similarity
    
    return similarity_matrix


def calculate_average_similarity(text_list: list, client: OpenAI, model: str = 'gpt-3.5-turbo') -> float:
    """
    计算文本列表中所有文本对的平均相似度
    
    Args:
        text_list: 文本列表，包含多个待比较的文本
        client: OpenAI客户端对象
        model: 使用的GPT模型，默认为'gpt-4o'
        
    Returns:
        float: 平均相似度值，范围[0, 1]
        
    Raises:
        ValueError: 当文本列表为空或只有一个元素时
    """
    similarity_matrix = calculate_list_similarity(text_list, client, model)
    
    if not similarity_matrix:
        return 0.0
    
    # 只取上三角矩阵的值（避免重复计算）
    similarities = []
    n = len(text_list)
    for i in range(n):
        for j in range(i + 1, n):
            if (i, j) in similarity_matrix:
                similarities.append(similarity_matrix[(i, j)])
    
    return sum(similarities) / len(similarities) if similarities else 0.0


def calculate_similarity(text_list: list, client : OpenAI, model: str = 'gpt-4o', return_type: str = 'matrix') -> dict | float:
    """
    计算文本相似度，使用GPT模型进行语义分析
    
    Args:
        text_list: 文本列表，包含多个待比较的文本
        client: OpenAI客户端对象
        model: 使用的GPT模型，默认为'gpt-4o'
        return_type: 返回类型，可选值：
                    - 'matrix': 返回相似度矩阵（默认）
                    - 'average': 返回平均相似度
    
    Returns:
        dict | float: 根据return_type返回相似度矩阵或平均相似度值
        
    Raises:
        ValueError: 当参数不合法时
    """
    if return_type == 'matrix':
        return calculate_list_similarity(text_list, client, model)
    elif return_type == 'average':
        return calculate_average_similarity(text_list, client, model)
    else:
        raise ValueError(f"不支持的返回类型: {return_type}，支持的类型: 'matrix', 'average'")


def calculate_text_similarity(text_list: list, client: OpenAI, model: str = 'gpt-3.5-turbo') -> float:
    """
    计算文本列表的平均相似度（简化入口函数）
    
    这是其他模块调用的主要入口，直接返回文本列表的平均相似度值。
    
    Args:
        text_list: 文本列表，包含多个待比较的文本
        model: 使用的GPT模型，默认为'gpt-4o'
    
    Returns:
        float: 平均相似度值，范围[0, 1]
        
    Raises:
        ValueError: 当文本列表为空或只有一个元素时
        
    Example:
        >>> texts = ["你好世界", "Hello World", "世界你好"]
        >>> similarity = calculate_text_similarity(texts)
        >>> print(f"平均相似度: {similarity:.3f}")
    """
    return calculate_average_similarity(text_list, client, model)