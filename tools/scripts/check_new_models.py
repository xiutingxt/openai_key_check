url = "https://api2.gptsapi.net/user/model_price"

default_models = ['claude-opus-4-5-20251101', 'claude-sonnet-4-5-20250929', 'gpt-5.2', "claude-sonnet-4-5", "claude-sonnet-4-5-20250929-thinking", "claude-haiku-4-5-20251001", "claude-opus-4-1-20250805", "claude-opus-4-1-20250805-thinking", "claude-opus-4-20250514", "claude-sonnet-4-20250514", "claude-sonnet-4-20250514-thinking", "claude-3-7-sonnet-20250219", "gpt-5.1", "gpt-5.1-chat", "gpt-5-chat", "gpt-5", "gpt-5-2025-08-07", "gpt-5-chat-latest", "gpt-5-mini", "gpt-5-mini-2025-08-07", "gpt-5-nano", "gpt-4.1", "gpt-4.1-2025-04-14", "gpt-4.1-mini", "gpt-4.1-nano", "o4-mini", "gpt-4o", "gpt-4o-mini", "gpt-4o-mini-2024-07-18", "gpt-4-turbo", "gpt-4-turbo-2024-04-09", "o3-mini", "o3-mini-2025-01-31", "o1", "o1-mini", "text-embedding-ada-002", "text-embedding-3-small", "text-embedding-3-large", "tts-1", "tts-1-hd", "whisper-1", "gemini-3-pro-preview", "gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.5-pro", "gemini-2.5-flash-nothinking", "gemini-2.0-flash", "DeepSeek", "deepseek-r1", "grok-4", "grok-3-mini", "grok-3-reasoner-r", "grok-3"]

invalid_models = ["claude-3-7-sonnet-20250219-thinking", "gpt-4o-2024-08-06"]

import requests

resp = requests.get(url)
data = resp.json()
data = data['data']

new_model_list = []
for product in data:
    model_list = product['modelList']
    for model_info in model_list:
        model_name = model_info['modelValue']
        if model_name not in default_models:
            new_model_list.append(model_name)

print(new_model_list)

