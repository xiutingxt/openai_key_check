"""
模型检查器配置
"""
from typing import Dict, List
from dataclasses import dataclass


@dataclass
class CheckerConfig:
    """检查器配置"""
    name: str
    description: str
    timeout: int = 30
    retry_count: int = 1


# 默认检查器配置
DEFAULT_CHECKER_CONFIGS = [
    CheckerConfig(
        name="chat",
        description="Chat completions check",
        timeout=30,
        retry_count=1
    ),
    CheckerConfig(
        name="responses", 
        description="Responses API check",
        timeout=30,
        retry_count=1
    ),
    CheckerConfig(
        name="embeddings",
        description="Embeddings check", 
        timeout=30,
        retry_count=1
    ),
    CheckerConfig(
        name="audio_speech",
        description="Audio speech synthesis check",
        timeout=60,
        retry_count=1
    ),
    CheckerConfig(
        name="audio_transcription",
        description="Audio transcription check", 
        timeout=60,
        retry_count=1
    ),
]

# 模型类型映射
MODEL_TYPE_MAPPING = {
    "chat": ["gpt-4", "gpt-3.5-turbo", "gpt-4-turbo", "gpt-4o"],
    "embeddings": ["text-embedding-ada-002", "text-embedding-3-small", "text-embedding-3-large"],
    "audio_speech": ["tts-1", "tts-1-hd"],
    "audio_transcription": ["whisper-1"],
    "responses": ["gpt-4", "gpt-3.5-turbo"]
}