"""
React前端API数据模型
定义所有用于React前端通信的Pydantic模型和枚举类型
"""

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# 枚举类型
class CheckStatus(str, Enum):
    """检查状态枚举"""
    SUCCESS = "success"
    FAILED = "failed"
    PENDING = "pending"
    CHECKING = "checking"


class ModelCheckStatus(str, Enum):
    """模型检查状态枚举"""
    SUCCESS = "success"
    FAILED = "failed"
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"


class TaskResultStatus(str, Enum):
    """任务结果状态枚举"""
    SUCCESS = "success"
    FAILED = "failed"
    PENDING = "pending"
    RUNNING = "running"


class TaskStatusEnum(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


# 请求模型
class SimpleCheckRequest(BaseModel):
    """简化的检查请求"""
    models: List[str] = Field(..., description="要检查的模型列表")
    timeout: Optional[int] = Field(30, description="超时时间(秒)")
    retry_count: Optional[int] = Field(2, description="重试次数")


class BatchCheckRequest(BaseModel):
    """批量密钥检查请求"""
    api_keys: List[str] = Field(..., description="API密钥列表")
    model: str = Field(..., description="要检查的模型")
    timeout: Optional[int] = Field(30, description="超时时间(秒)")
    retry_count: Optional[int] = Field(2, description="重试次数")


class ModelAvailabilityRequest(BaseModel):
    """模型可用性检查请求"""
    model: str = Field(..., description="模型名称")
    api_key: str = Field(..., description="API密钥")


class ModelFunctionalityRequest(BaseModel):
    """模型功能检查请求"""
    model: str = Field(..., description="模型名称")
    api_key: str = Field(..., description="API密钥")


class BatchModelCheckRequest(BaseModel):
    """批量模型检查请求"""
    api_key: str = Field(..., description="API密钥")
    models: Optional[List[str]] = Field(None, description="要检查的模型列表")


# 响应模型
class TaskResult(BaseModel):
    """任务结果"""
    api_key: Optional[str] = None
    model: str
    status: TaskResultStatus
    response_time: Optional[float] = None
    error: Optional[str] = None
    tokens_used: Optional[int] = None
    model_info: Optional[Dict[str, Any]] = None


class ModelCheckResult(BaseModel):
    """模型检查结果"""
    model: str
    status: ModelCheckStatus
    response_time: Optional[float] = None
    error: Optional[str] = None
    parameters: Optional[Dict[str, bool]] = None
    message: Optional[str] = None


class CheckResult(BaseModel):
    """模型检查结果"""
    check_name: str
    model: str
    status: CheckStatus
    response_time: Optional[float] = None
    error: Optional[str] = None
    check_type: Optional[str] = None
    parameters: Optional[Dict[str, bool]] = None
    message: Optional[str] = None


class TaskStatus(BaseModel):
    """任务状态"""
    task_id: str
    status: TaskStatusEnum
    results: List[TaskResult] = []
    progress: float = 0.0


# 评测接口相关模型
class EvaluationRequest(BaseModel):
    """评测请求模型"""
    api_key: str = Field(..., description="API密钥")
    model: str = Field(..., description="要评测的模型")
    datasets: List[str] = Field(..., description="评测数据集列表")
    budget_usd: float = Field(5.0, description="总预算（美元）")
    batch_size: Optional[int] = Field(8, description="批量大小")
    max_workers: Optional[int] = Field(4, description="最大并发数")
    price_per_1k_tokens: Optional[float] = Field(None, description="每千token价格，如果为None则使用模型默认价格")


class EvaluationResult(BaseModel):
    """单个数据集评测结果"""
    dataset: str
    dataset_name: str
    accuracy: float
    n_samples: int
    cost_usd: float
    total_tokens: int
    per_subject: Optional[Dict[str, float]] = None


class EvaluationSummary(BaseModel):
    """评测汇总结果"""
    model: str
    total_cost: float
    total_samples: int
    weighted_avg_accuracy: float
    successful_evals: int
    failed_evals: int
    all_results: Dict[str, EvaluationResult]


class EvaluationResponse(BaseModel):
    """评测响应"""
    task_id: str
    status: TaskStatusEnum
    summary: Optional[EvaluationSummary] = None
    error: Optional[str] = None


