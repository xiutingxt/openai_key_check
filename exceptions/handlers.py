"""
统一异常处理系统
提供异常分类、处理策略和恢复机制
"""

import logging
import time
from typing import Type, Dict, Any, Optional, Callable, List
from enum import Enum
from dataclasses import dataclass
from openai import (
    OpenAIError, APIError, RateLimitError, APITimeoutError,
    APIConnectionError, BadRequestError, AuthenticationError,
    PermissionDeniedError, NotFoundError, ConflictError,
    UnprocessableEntityError
)


class ErrorType(Enum):
    """错误类型枚举"""
    NETWORK = "network"  # 网络相关错误
    AUTHENTICATION = "authentication"  # 认证错误
    PERMISSION = "permission"  # 权限错误
    RATE_LIMIT = "rate_limit"  # 频率限制
    INVALID_REQUEST = "invalid_request"  # 无效请求
    SERVER_ERROR = "server_error"  # 服务器错误
    TIMEOUT = "timeout"  # 超时错误
    UNKNOWN = "unknown"  # 未知错误


class ErrorSeverity(Enum):
    """错误严重程度"""
    LOW = "low"  # 低，可忽略
    MEDIUM = "medium"  # 中，需要重试
    HIGH = "high"  # 高，需要人工干预
    CRITICAL = "critical"  # 严重，需要立即处理


@dataclass
class ErrorInfo:
    """错误信息"""
    error_type: ErrorType
    severity: ErrorSeverity
    message: str
    original_error: Exception
    context: Dict[str, Any] = None
    timestamp: float = None
    retry_count: int = 0
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()
        if self.context is None:
            self.context = {}


class ErrorClassifier:
    """错误分类器"""
    
    # 错误类型映射
    ERROR_TYPE_MAPPING: Dict[Type[Exception], ErrorType] = {
        APIConnectionError: ErrorType.NETWORK,
        APITimeoutError: ErrorType.TIMEOUT,
        AuthenticationError: ErrorType.AUTHENTICATION,
        PermissionDeniedError: ErrorType.PERMISSION,
        RateLimitError: ErrorType.RATE_LIMIT,
        BadRequestError: ErrorType.INVALID_REQUEST,
        NotFoundError: ErrorType.INVALID_REQUEST,
        ConflictError: ErrorType.INVALID_REQUEST,
        UnprocessableEntityError: ErrorType.INVALID_REQUEST,
    }
    
    # 错误严重程度映射
    SEVERITY_MAPPING: Dict[ErrorType, ErrorSeverity] = {
        ErrorType.NETWORK: ErrorSeverity.MEDIUM,
        ErrorType.TIMEOUT: ErrorSeverity.MEDIUM,
        ErrorType.AUTHENTICATION: ErrorSeverity.HIGH,
        ErrorType.PERMISSION: ErrorSeverity.HIGH,
        ErrorType.RATE_LIMIT: ErrorSeverity.MEDIUM,
        ErrorType.INVALID_REQUEST: ErrorSeverity.LOW,
        ErrorType.SERVER_ERROR: ErrorSeverity.HIGH,
        ErrorType.UNKNOWN: ErrorSeverity.MEDIUM,
    }
    
    @classmethod
    def classify_error(cls, error: Exception, context: Dict[str, Any] = None) -> ErrorInfo:
        """
        分类错误
        
        Args:
            error: 异常对象
            context: 错误上下文信息
            
        Returns:
            错误信息对象
        """
        # 确定错误类型
        error_type = ErrorType.UNKNOWN
        for error_class, mapped_type in cls.ERROR_TYPE_MAPPING.items():
            if isinstance(error, error_class):
                error_type = mapped_type
                break
        
        # 确定严重程度
        severity = cls.SEVERITY_MAPPING.get(error_type, ErrorSeverity.MEDIUM)
        
        # 特殊处理某些错误
        if isinstance(error, RateLimitError):
            # 根据限制时间调整严重程度
            if hasattr(error, 'retry_after') and error.retry_after and error.retry_after > 60:
                severity = ErrorSeverity.HIGH
        
        return ErrorInfo(
            error_type=error_type,
            severity=severity,
            message=str(error),
            original_error=error,
            context=context or {}
        )


class RecoveryStrategy:
    """恢复策略基类"""
    
    def __init__(self, max_attempts: int = 3):
        self.max_attempts = max_attempts
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def can_recover(self, error_info: ErrorInfo) -> bool:
        """
        判断是否可以恢复
        
        Args:
            error_info: 错误信息
            
        Returns:
            是否可以恢复
        """
        return error_info.retry_count < self.max_attempts
    
    def recover(self, error_info: ErrorInfo, operation: Callable, *args, **kwargs) -> Any:
        """
        执行恢复操作
        
        Args:
            error_info: 错误信息
            operation: 要重试的操作
            *args: 操作参数
            **kwargs: 操作关键字参数
            
        Returns:
            操作结果
            
        Raises:
            原始异常: 如果无法恢复
        """
        raise NotImplementedError("子类必须实现此方法")


class RetryStrategy(RecoveryStrategy):
    """重试策略"""
    
    def __init__(self, max_attempts: int = 3, base_delay: float = 1.0, backoff_factor: float = 2.0):
        super().__init__(max_attempts)
        self.base_delay = base_delay
        self.backoff_factor = backoff_factor
    
    def recover(self, error_info: ErrorInfo, operation: Callable, *args, **kwargs) -> Any:
        """执行重试"""
        if not self.can_recover(error_info):
            raise error_info.original_error
        
        # 计算延迟时间（指数退避）
        delay = self.base_delay * (self.backoff_factor ** error_info.retry_count)
        
        self.logger.warning(
            f"重试操作 (第{error_info.retry_count + 1}次)，"
            f"延迟 {delay:.2f} 秒，错误: {error_info.message}"
        )
        
        time.sleep(delay)
        
        # 更新重试次数
        error_info.retry_count += 1
        
        # 执行操作
        return operation(*args, **kwargs)


class RateLimitStrategy(RecoveryStrategy):
    """频率限制处理策略"""
    
    def recover(self, error_info: ErrorInfo, operation: Callable, *args, **kwargs) -> Any:
        """处理频率限制"""
        if not self.can_recover(error_info):
            raise error_info.original_error
        
        # 获取重试延迟时间
        delay = 60  # 默认延迟60秒
        if hasattr(error_info.original_error, 'retry_after'):
            delay = error_info.original_error.retry_after
        
        self.logger.warning(
            f"遇到频率限制，等待 {delay} 秒后重试，"
            f"错误: {error_info.message}"
        )
        
        time.sleep(delay)
        error_info.retry_count += 1
        
        return operation(*args, **kwargs)


class AuthenticationStrategy(RecoveryStrategy):
    """认证错误处理策略"""
    
    def recover(self, error_info: ErrorInfo, operation: Callable, *args, **kwargs) -> Any:
        """处理认证错误"""
        self.logger.error(
            f"认证错误，无法自动恢复: {error_info.message}"
        )
        # 认证错误通常需要人工干预，不进行重试
        raise error_info.original_error


class APIExceptionHandler:
    """API异常处理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
        self.strategies: Dict[ErrorType, RecoveryStrategy] = {
            ErrorType.NETWORK: RetryStrategy(max_attempts=3),
            ErrorType.TIMEOUT: RetryStrategy(max_attempts=2),
            ErrorType.RATE_LIMIT: RateLimitStrategy(max_attempts=2),
            ErrorType.AUTHENTICATION: AuthenticationStrategy(max_attempts=1),
            ErrorType.PERMISSION: AuthenticationStrategy(max_attempts=1),
            ErrorType.INVALID_REQUEST: RetryStrategy(max_attempts=1),
            ErrorType.SERVER_ERROR: RetryStrategy(max_attempts=2),
            ErrorType.UNKNOWN: RetryStrategy(max_attempts=1),
        }
        
        # 错误统计
        self.error_stats: Dict[str, int] = {}
    
    def handle_exception(self, error: Exception, context: Dict[str, Any] = None) -> ErrorInfo:
        """
        处理异常
        
        Args:
            error: 异常对象
            context: 错误上下文
            
        Returns:
            错误信息
        """
        error_info = ErrorClassifier.classify_error(error, context)
        
        # 记录错误统计
        error_key = f"{error_info.error_type.value}_{type(error).__name__}"
        self.error_stats[error_key] = self.error_stats.get(error_key, 0) + 1
        
        # 记录日志
        self._log_error(error_info)
        
        return error_info
    
    def execute_with_recovery(self, operation: Callable, *args, **kwargs) -> Any:
        """
        执行操作，带自动恢复
        
        Args:
            operation: 要执行的操作
            *args: 操作参数
            **kwargs: 操作关键字参数
            
        Returns:
            操作结果
        """
        last_error_info = None
        
        while True:
            try:
                return operation(*args, **kwargs)
            except Exception as e:
                # 处理异常
                error_info = self.handle_exception(e, {
                    "operation": operation.__name__,
                    "args": args,
                    "kwargs": kwargs
                })
                
                last_error_info = error_info
                
                # 获取恢复策略
                strategy = self.strategies.get(error_info.error_type)
                if not strategy:
                    self.logger.error(f"没有找到错误类型 {error_info.error_type} 的恢复策略")
                    raise e
                
                # 尝试恢复
                try:
                    return strategy.recover(error_info, operation, *args, **kwargs)
                except Exception as recovery_error:
                    self.logger.error(f"恢复失败: {recovery_error}")
                    if not strategy.can_recover(error_info):
                        raise recovery_error
                    continue
    
    def _log_error(self, error_info: ErrorInfo):
        """记录错误日志"""
        log_level = {
            ErrorSeverity.LOW: logging.INFO,
            ErrorSeverity.MEDIUM: logging.WARNING,
            ErrorSeverity.HIGH: logging.ERROR,
            ErrorSeverity.CRITICAL: logging.CRITICAL,
        }.get(error_info.severity, logging.ERROR)
        
        self.logger.log(
            log_level,
            f"[{error_info.error_type.value.upper()}] "
            f"{error_info.message} "
            f"(严重程度: {error_info.severity.value})"
        )
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """获取错误统计信息"""
        return {
            "error_counts": self.error_stats.copy(),
            "total_errors": sum(self.error_stats.values()),
            "most_common": max(self.error_stats.items(), key=lambda x: x[1]) if self.error_stats else None
        }
    
    def reset_statistics(self):
        """重置错误统计"""
        self.error_stats.clear()


# 全局异常处理器实例
exception_handler = APIExceptionHandler()


def get_exception_handler() -> APIExceptionHandler:
    """获取异常处理器实例"""
    return exception_handler


def handle_api_exception(error: Exception, context: Dict[str, Any] = None) -> ErrorInfo:
    """处理API异常的便捷函数"""
    return exception_handler.handle_exception(error, context)


def execute_with_retry(operation: Callable, *args, **kwargs) -> Any:
    """执行操作并自动重试的便捷函数"""
    return exception_handler.execute_with_recovery(operation, *args, **kwargs)


if __name__ == "__main__":
    # 测试异常处理
    handler = get_exception_handler()
    
    def failing_operation():
        import random
        if random.random() < 0.7:
            raise APIConnectionError("模拟网络错误")
        return "成功"
    
    try:
        result = execute_with_retry(failing_operation)
        print(f"操作结果: {result}")
    except Exception as e:
        print(f"操作最终失败: {e}")
    
    # 打印错误统计
    stats = handler.get_error_statistics()
    print(f"错误统计: {stats}")