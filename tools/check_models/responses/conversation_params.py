"""
Responses API对话相关参数检查器 - 兼容BaseCheckProcess
"""

from typing import Dict, Any
from .base import ParameterChecker
from config.const import Prompts
from utils.context_validator import validate_conversation_context
from utils.instructions_validator import validate_instruction_following
from utils.logging_config import get_logger

logger = get_logger(__name__)


class ConversationChecker(ParameterChecker):
    """conversation参数检查器"""
    
    def check(self, model: str) -> bool:
        """检查conversation参数是否有效"""
        try:
            resp1 = self.service.create_response(model, Prompts.CONVERSATION_GREETING)
            conversation = resp1.conversation
            
            resp2 = self.service.create_response(model, Prompts.CONVERSATION_FOLLOWUP, conversation=conversation)

            resp3 = self.service.create_response(model, Prompts.CONVERSATION_SUMMARY, conversation=conversation)

            # 验证conversation上下文是否正确
            conversation_pairs = [
                (Prompts.CONVERSATION_GREETING, resp1.output_text),
                (Prompts.CONVERSATION_FOLLOWUP, resp2.output_text),
                (Prompts.CONVERSATION_SUMMARY, resp3.output_text)
            ]
            
            is_context_valid = validate_conversation_context(
                self.client, conversation_pairs
            )
            
            return is_context_valid
        except Exception as e:
            logger.error(f'Error checking conversation: {e}')
            return False


class InstructionsChecker(ParameterChecker):
    """instructions参数检查器"""
    
    def check(self, model: str) -> bool:
        """检查instructions参数是否有效"""
        try:
            resp = self.service.create_response(
                model,
                Prompts.MORNING_DESC,
                instructions=Prompts.CLASSICAL_CHINESE_POET
            )
            # 使用LLM验证回复是否遵循了指令
            is_valid = validate_instruction_following(
                self.client,
                Prompts.MORNING_DESC, 
                Prompts.CLASSICAL_CHINESE_POET, 
                resp.output_text
            )
            return is_valid
        except Exception as e:
            logger.error(f'Error checking instructions: {e}')
            return False


class PreviousResponseIdChecker(ParameterChecker):
    """previous_response_id参数检查器"""
    
    def check(self, model: str) -> bool:
        """检查previous_response_id参数是否有效"""
        try:
            resp1 = self.service.create_response(model, Prompts.CONVERSATION_GREETING)
            logger.info(f'resp1: {resp1.output_text}')
            
            resp2 = self.service.create_response(
                model, Prompts.CONVERSATION_FOLLOWUP, previous_response_id=resp1.id
            )
            logger.info(f'resp2: {resp2.output_text}')
            return True
        except Exception as e:
            logger.error(f'Error checking previous_response_id: {e}')
            return False


class SummaryChecker(ParameterChecker):
    """summary参数检查器"""
    
    def check(self, model: str) -> bool:
        """检查summary参数是否有效"""
        try:
            resp = self.service.create_response(
                model, Prompts.GREETING, summary='auto'
            )
            logger.info(resp.model_dump_json())
            return True
        except Exception as e:
            logger.error(f'Error checking summary: {e}')
            return False