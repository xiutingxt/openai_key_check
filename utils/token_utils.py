import tiktoken


# OpenAI 官方推荐：按模型选择 encoding
def get_encoding_for_model(model: str):
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError:
        # fallback（安全）
        return tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str, model: str) -> int:
    if not text:
        return 0
    enc = get_encoding_for_model(model)
    return len(enc.encode(text))


def count_chat_prompt_tokens(messages, model: str) -> int:
    """
    精确近似 OpenAI ChatCompletion token 计算
    """
    enc = get_encoding_for_model(model)

    # 不同模型有微差，这里使用通用近似
    tokens_per_message = 3
    tokens_per_name = 1

    num_tokens = 0
    for m in messages:
        num_tokens += tokens_per_message
        for k, v in m.items():
            num_tokens += len(enc.encode(v))
            if k == "name":
                num_tokens += tokens_per_name
    num_tokens += 3  # assistant priming
    return num_tokens
