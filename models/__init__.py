"""
数据模型包
包含所有用于API通信的Pydantic模型定义
"""

from .models import (
    # 枚举类型
    ModelCheckStatus,
    TaskResultStatus,
    TaskStatusEnum,
    
    # 请求模型
    SimpleCheckRequest,
    BatchCheckRequest,
    ModelAvailabilityRequest,
    ModelFunctionalityRequest,
    BatchModelCheckRequest,
    
    # 响应模型
    TaskResult,
    ModelCheckResult,
    TaskStatus,
)

__all__ = [
    # 枚举类型
    "ModelCheckStatus",
    "TaskResultStatus", 
    "TaskStatusEnum",
    
    # 请求模型
    "SimpleCheckRequest",
    "BatchCheckRequest",
    "ModelAvailabilityRequest",
    "ModelFunctionalityRequest",
    "BatchModelCheckRequest",
    
    # 响应模型
    "TaskResult",
    "ModelCheckResult",
    "TaskStatus",
]