"""
模型检查器模块

提供OpenAI模型可用性检查功能，支持多种API端点的验证。
"""

from .check_models_valid import (
    ModelCheckResult,
    ModelChecker, 
    ModelValidator,
    check_models
)
from utils.logger import ModelCheckLogger, default_logger
from config.config import CheckerConfig, DEFAULT_CHECKER_CONFIGS, MODEL_TYPE_MAPPING
from utils.client import (
    chat_create,
    responses_create, 
    embeddings_create,
    audio_speech_create,
    audio_transcriptions_create
)
from config.const import DEFAULT_PROMPT, DEFAULT_MODEL, MAX_RETRIES, PROJECT_DIR

__version__ = "1.0.0"
__author__ = "OpenAI Key Check Team"

__all__ = [
    "ModelCheckResult",
    "ModelChecker", 
    "ModelValidator",
    "check_models",
    "ModelCheckLogger",
    "default_logger",
    "CheckerConfig", 
    "DEFAULT_CHECKER_CONFIGS",
    "MODEL_TYPE_MAPPING",
    "chat_create",
    "responses_create", 
    "embeddings_create",
    "audio_speech_create",
    "audio_transcriptions_create",
    "DEFAULT_PROMPT",
    "DEFAULT_MODEL", 
    "MAX_RETRIES",
    "PROJECT_DIR"
]