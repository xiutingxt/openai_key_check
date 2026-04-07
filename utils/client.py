import os
import wave
import numpy as np
from openai import OpenAI

from config.const import DEFAULT_PROMPT
from factories.client_manager import get_client_manager

# _client = None
#
# def get_client():
#     global _client
#     if _client is None:
#         _client = OpenAI(
#             api_key=os.getenv("OPENAI_API_KEY"),
#             base_url=os.getenv("OPENAI_BASE_URL"),
#         )
#     return _client


def chat_create(client: OpenAI, model: str, prompt: str=DEFAULT_PROMPT, **kwargs):
    """
    使用提供的客户端进行聊天API调用
    
    Args:
        client: OpenAI客户端实例
        model: 模型名称
        prompt: 提示词
        **kwargs: 其他参数
        
    Returns:
        聊天响应
    """
    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt}
            ],
            model=model,
            **kwargs
        )
        print(chat_completion.choices[0].message.content)
        return chat_completion
    except Exception as e:
        # 标记客户端错误
        manager = get_client_manager()
        manager.mark_client_error(
            api_key=client.api_key,
            base_url=client.base_url
        )
        raise


def chat_create_with_config(api_key: str, base_url: str, model: str, 
                           prompt: str=DEFAULT_PROMPT, **kwargs):
    """
    使用配置创建客户端并进行聊天API调用
    
    Args:
        api_key: API密钥
        base_url: 基础URL
        model: 模型名称
        prompt: 提示词
        **kwargs: 其他参数
        
    Returns:
        聊天响应
    """
    manager = get_client_manager()
    client, is_new = manager.get_client(api_key, base_url, **kwargs)
    
    try:
        return chat_create(client, model, prompt, **kwargs)
    except Exception as e:
        if is_new:
            # 如果是新创建的客户端出错，重置健康状态以便下次重试
            manager.reset_client_health(api_key, base_url)
        raise


def responses_create(client: OpenAI, model: str, prompt: str=DEFAULT_PROMPT, **kwargs):
    responses = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": prompt}
        ],
        **kwargs
    )
    print(responses.output_text)
    return responses


def embeddings_create(client: OpenAI, model: str, prompt: str=DEFAULT_PROMPT):
    response = client.embeddings.create(
        model=model,
        input=[
            prompt
        ]
    )
    for i, emb in enumerate(response.data):
        print(f"第{i+1}条文本的embedding向量长度: {len(emb.embedding)}")
    return response


def audio_speech_create(client: OpenAI, model: str, prompt: str=DEFAULT_PROMPT):
    responses = client.audio.speech.create(
        model=model,
        voice='alloy',
        input=prompt,
    )
    audio_bytes = responses.read()
    print(f'音频长度：{len(audio_bytes)} 字节')


def audio_transcriptions_create(client: OpenAI, model: str):
    # 生成1秒静音音频
    rate = 16000
    data = np.zeros(rate, dtype=np.int16)
    with wave.open("silent.wav", "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(data.tobytes())
    with open("silent.wav", "rb") as f:
        result = client.audio.transcriptions.create(
            model=model,
            file=f
        )

    print(result.text)
    return result



