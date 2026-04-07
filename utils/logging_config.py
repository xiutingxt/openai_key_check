"""
统一日志配置模块
为整个项目提供统一的日志配置和日志记录器
"""

import logging
import os
from pathlib import Path
from typing import Optional

from config.settings import get_settings


class LoggingConfig:
    """日志配置类"""
    
    def __init__(self):
        self.settings = get_settings()
        self._configured = False
        
    def configure_logging(self, log_file: Optional[str] = None):
        """配置全局日志系统"""
        if self._configured:
            return
            
        # 获取日志级别
        log_level_name = self.settings.output.log_level
        log_level = getattr(logging, log_level_name.upper(), logging.INFO)
        
        # 设置根日志记录器
        root_logger = logging.getLogger()
        root_logger.setLevel(log_level)
        
        # 清除现有的handler，避免重复
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # 创建标准格式
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # 控制台handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
        
        # 文件handler（如果启用详细日志）
        if self.settings.output.save_detailed_logs:
            if log_file:
                log_path = Path(log_file)
            else:
                log_path = Path(self.settings.output.results_dir) / "logs" / "app.log"
            
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = logging.FileHandler(log_path, encoding='utf-8')
            file_handler.setLevel(log_level)
            file_handler.setFormatter(formatter)
            root_logger.addHandler(file_handler)
        
        self._configured = True
        
        # 记录配置完成
        root_logger.info(f"日志系统已配置，级别: {log_level_name}")
        if self.settings.output.save_detailed_logs:
            root_logger.info(f"日志文件: {log_path}")
    
    def get_logger(self, name: str) -> logging.Logger:
        """获取指定名称的日志记录器"""
        if not self._configured:
            self.configure_logging()
        
        return logging.getLogger(name)


# 全局日志配置实例
logging_config = LoggingConfig()


# 便捷函数
def configure_logging(log_file: Optional[str] = None):
    """配置全局日志系统"""
    return logging_config.configure_logging(log_file)


def get_logger(name: str) -> logging.Logger:
    """获取指定名称的日志记录器"""
    return logging_config.get_logger(name)


# 模块级别的便捷函数
def get_module_logger():
    """获取当前模块的日志记录器"""
    import inspect
    # 获取调用此函数的模块名称
    frame = inspect.currentframe()
    try:
        # 跳过当前函数和get_logger函数的帧
        caller_frame = frame.f_back.f_back
        module_name = caller_frame.f_globals.get('__name__', '__main__')
        return get_logger(module_name)
    finally:
        del frame


if __name__ == "__main__":
    # 测试日志配置
    configure_logging()
    
    test_logger = get_logger("test_module")
    test_logger.info("日志配置测试 - 信息级别")
    test_logger.debug("日志配置测试 - 调试级别")
    test_logger.warning("日志配置测试 - 警告级别")
    test_logger.error("日志配置测试 - 错误级别")
    
    print("日志配置测试完成")