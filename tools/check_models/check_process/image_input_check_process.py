import base64
import mimetypes
import os
from openai import OpenAI

from config.const import MAX_RETRIES, PROJECT_DIR, Prompts
from utils.retry_decorator import RetryDecorator
from .base_check_process import BaseCheckProcess
from utils.logging_config import get_logger

logger = get_logger(__name__)


class ImageInputCheckProcess(BaseCheckProcess):
    """
    检查图片输入能力的流程
    """
    def __init__(self, client: OpenAI, model: str, image_path: str = ''):
        if not image_path:
            image_path = PROJECT_DIR + '/assets/test.png'
        print(image_path)
        super().__init__(client, model)
        self.image_path = image_path

    @staticmethod
    def to_data_url_from_file(file_path: str):
        """将本地图片转换为 data:image/...;base64,xxx 格式"""
        try:
            mime, _ = mimetypes.guess_type(file_path)
            if mime is None:
                mime = "image/png"

            with open(file_path, "rb") as f:
                data = f.read()

            b64 = base64.b64encode(data).decode("utf-8")
            return f"data:{mime};base64,{b64}"
        except Exception as e:
            logger.error(f"图片转换失败: {e}")
            raise

    @RetryDecorator(max_retries=MAX_RETRIES)
    def execute(self):
        try:
            data_url = self.to_data_url_from_file(self.image_path)
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": Prompts.IMAGE_INPUT_PROMPT},
                            {"type": "image_url", "image_url": {"url": data_url}},
                        ],
                    }
                ],
                max_tokens=300,
            )
            logger.info(response.choices[0].message.content)
        except Exception as e:
            # 检查是否是模型不支持图像输入的错误
            error_msg = str(e).lower()
            if any(keyword in error_msg for keyword in [
                "not supported", "unsupported", "invalid_request_error", 
                "image", "vision", "multimodal", "model does not support"
            ]):
                logger.warning(f"模型不支持图像输入功能: {e}")
                raise Exception(f"模型不支持图像输入功能: {e}")
            else:
                logger.error(f"图像输入能力检查失败: {e}")
                raise