import os
import time
import tiktoken
from openai import OpenAI
from typing import Tuple

# =========================
# 配置区
# =========================
MODEL_NAME = "gpt-4.1"          # 可替换，如 gpt-4.1-mini / gpt-4o / gpt-4.1
MAX_OUTPUT_TOKENS = 16
LOWER_BOUND = 100_000             # 起始下界
UPPER_BOUND = 3000_000           # 起始上界（可根据模型预期调整）
SLEEP_SECONDS = 0.5             # 防止触发速率限制

base_url = "https://aiproxy.lmzgc.cn:8080/v1"
api_key = "your-api-key"

client = OpenAI(api_key=api_key, base_url=base_url)

# =========================
# Tokenizer
# =========================
def get_tokenizer(model: str):
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError:
        return tiktoken.get_encoding("cl100k_base")

tokenizer = get_tokenizer(MODEL_NAME)

# =========================
# 构造指定 token 数的 prompt
# =========================
def build_prompt(target_tokens: int) -> str:
    base_text = "hello world "
    tokens = tokenizer.encode(base_text)
    repeat = target_tokens // len(tokens) + 1
    text = base_text * repeat
    final_tokens = tokenizer.encode(text)
    return tokenizer.decode(final_tokens[:target_tokens])

# =========================
# 调用模型测试是否成功
# =========================
def try_context(prompt_tokens: int) -> bool:
    prompt = build_prompt(prompt_tokens)

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "You are a test assistant."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=MAX_OUTPUT_TOKENS,
            temperature=0,
            timeout=120,
        )

        usage = response.usage
        print(
            f"    [USAGE] prompt={usage.prompt_tokens}, "
            f"completion={usage.completion_tokens}, "
            f"total={usage.total_tokens}"
        )

        return True

    except Exception as e:
        msg = str(e).lower()
        if any(k in msg for k in [
            "maximum context length",
            "context length",
            "payload",
            "too large",
            "timeout"
        ]):
            print("    [USAGE] exceeded or failed before usage returned")
            return False
        raise


# =========================
# 二分搜索最大上下文
# =========================
def find_max_prompt_tokens(low: int, high: int) -> Tuple[int, int]:
    best = low

    while low <= high:
        mid = (low + high) // 2
        print(f"Testing prompt_tokens={mid} ...")

        ok = try_context(mid)
        time.sleep(SLEEP_SECONDS)

        if ok:
            best = mid
            low = mid + 1
            print(f"  ✓ OK")
        else:
            high = mid - 1
            print(f"  ✗ Exceeded")

    return best, best + MAX_OUTPUT_TOKENS

# =========================
# 主入口
# =========================
if __name__ == "__main__":
    max_prompt, max_total = find_max_prompt_tokens(
        LOWER_BOUND, UPPER_BOUND
    )

    print("\n========== RESULT ==========")
    print(f"Model: {MODEL_NAME}")
    print(f"Max prompt tokens: {max_prompt}")
    print(f"Max total context (prompt + completion): {max_total}")
