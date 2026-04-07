"""
重构后的API端点
提供5个核心功能模块：密钥检查、模型可用性检查、模型功能检查、参数支持检查、模型评测
"""

import asyncio
import time
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks
from openai import OpenAI
from openai import BadRequestError

# 导入模型定义
from models.models import (
    SimpleCheckRequest,
    BatchCheckRequest,
    ModelAvailabilityRequest,
    ModelFunctionalityRequest,
    BatchModelCheckRequest,
    TaskResult,
    ModelCheckResult,
    TaskStatus,
    ModelCheckStatus,
    TaskResultStatus,
    TaskStatusEnum,
    EvaluationRequest,
    EvaluationResponse,
    EvaluationSummary,
    EvaluationResult,
    CheckResult,
    CheckStatus
)

# 导入检查工具
from tools.check_client.check_keys import check_keys_with_results
from tools.check_models.check_models_valid import check_models
from tools.check_models.check_model_functions import check_model_functions
from tools.check_models.check_param_chain import create_chat_completion_check_chain, create_responses_check_chain
from tools.check_models.eval_with_budget import run_eval_multiple, run_eval_enhanced

from config.settings import get_settings
from utils.client import chat_create as utils_chat_create
from factories.client_manager import get_client_manager

# 创建路由器
router = APIRouter(prefix="/api", tags=["react"])

# 临时任务存储
active_react_tasks: Dict[str, TaskStatus] = {}

# 评测任务存储
active_evaluation_tasks: Dict[str, EvaluationResponse] = {}


# ============================================================
# 1. 密钥检查接口
# ============================================================

@router.post("/check-keys")
async def check_api_keys(request: BatchCheckRequest):
    """检查提供的所有API密钥是否生效"""
    try:
        # 获取配置
        settings = get_settings()
        base_url = settings.api.base_url
        
        # 调用密钥检查工具
        results = check_keys_with_results(
            key_list=request.api_keys,
            model=request.model,
            base_url=base_url,
            timeout=request.timeout
        )
        
        # 转换为前端需要的格式
        formatted_results = []
        for result in results:
            formatted_results.append({
                "api_key": result.message,
                "model": request.model,
                "status": result.status.value,
                "response_time": result.response_time,
                "error": result.error
            })
        
        return {
            "success": True,
            "results": formatted_results,
            "total": len(results),
            "success_count": len([r for r in results if r.status == CheckStatus.SUCCESS]),
            "failed_count": len([r for r in results if r.status == CheckStatus.FAILED])
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"密钥检查失败: {str(e)}")


# ============================================================
# 2. 模型可用性检查接口
# ============================================================

@router.post("/check-models")
async def check_models_availability(request: BatchModelCheckRequest):
    """检查模型是否可用"""
    try:
        # 获取配置
        settings = get_settings()
        base_url = settings.api.base_url
        
        # 创建OpenAI客户端
        client = OpenAI(
            api_key=request.api_key,
            base_url=base_url,
            timeout=30
        )
        
        # 使用自定义模型列表
        if request.models:
            models_to_check = request.models
        else:
            raise HTTPException(status_code=400, detail="请输入要检查的模型列表")
        
        # 调用模型检查工具
        check_results = check_models(models_to_check, client)
        
        # 转换为前端需要的格式
        formatted_results = []
        for model in models_to_check:
            # 查找该模型的所有检查结果
            model_results = []
            for check_type, results in check_results.items():
                for result in results:
                    if result.model == model:
                        model_results.append({
                            "check_type": check_type,
                            "status": result.status.value,
                            "response_time": result.response_time,
                            "error": result.error
                        })
            
            # 计算总体状态
            success_checks = len([r for r in model_results if r["status"] == "success"])
            total_checks = len(model_results)
            overall_status = "success" if success_checks == total_checks else "failed"
            
            formatted_results.append({
                "model": model,
                "status": overall_status,
                "checks": model_results,
                "success_count": success_checks,
                "total_checks": total_checks
            })
        
        return {
            "success": True,
            "results": formatted_results
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"模型可用性检查失败: {str(e)}")


# ============================================================
# 3. 模型功能检查接口
# ============================================================

@router.post("/check-model-functions")
async def check_model_functions_endpoint(request: ModelFunctionalityRequest):
    """检查模型是否支持常用功能特性"""
    try:
        # 获取配置
        settings = get_settings()
        base_url = settings.api.base_url
        
        # 创建OpenAI客户端
        client = OpenAI(
            api_key=request.api_key,
            base_url=base_url,
            timeout=30
        )
        
        # 调用模型功能检查工具
        check_model_functions(client, request.model)
        
        # 由于check_model_functions函数内部执行检查流程，这里返回成功状态
        return {
            "success": True,
            "message": f"模型 {request.model} 功能检查已完成",
            "model": request.model
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"模型功能检查失败: {str(e)}")


# ============================================================
# 4. 参数支持检查接口
# ============================================================

@router.post("/check-parameters")
async def check_model_parameters(request: ModelFunctionalityRequest):
    """检查模型是否支持chat/responses常用的参数"""
    try:
        # 获取配置
        settings = get_settings()
        base_url = settings.api.base_url
        
        # 创建OpenAI客户端
        client = OpenAI(
            api_key=request.api_key,
            base_url=base_url,
            timeout=30
        )
        
        # 创建参数检查链
        chat_chain = create_chat_completion_check_chain(client, request.model)
        responses_chain = create_responses_check_chain(client, request.model)
        
        # 执行检查
        chat_results = chat_chain.execute()
        responses_results = responses_chain.execute()
        
        # 格式化结果
        formatted_results = {
            "chat_completion": [
                {
                    "check_name": result.check_name,
                    "status": result.status.value,
                    "error": result.error
                }
                for result in chat_results
            ],
            "responses": [
                {
                    "check_name": result.check_name,
                    "status": result.status.value,
                    "error": result.error
                }
                for result in responses_results
            ]
        }
        
        # 计算统计信息
        chat_success = len([r for r in chat_results if r.status == CheckStatus.SUCCESS])
        responses_success = len([r for r in responses_results if r.status == CheckStatus.SUCCESS])
        
        return {
            "success": True,
            "model": request.model,
            "results": formatted_results,
            "statistics": {
                "chat_completion": {
                    "success": chat_success,
                    "total": len(chat_results),
                    "success_rate": round(chat_success / len(chat_results) * 100, 2)
                },
                "responses": {
                    "success": responses_success,
                    "total": len(responses_results),
                    "success_rate": round(responses_success / len(responses_results) * 100, 2)
                }
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"参数支持检查失败: {str(e)}")


# ============================================================
# 5. 模型评测接口
# ============================================================

@router.post("/evaluate-model")
async def evaluate_model(request: EvaluationRequest, background_tasks: BackgroundTasks):
    """给定预算和数据集，对模型进行评测"""
    try:
        # 生成任务ID
        task_id = f"eval_{int(time.time() * 1000000)}"
        
        # 创建初始任务状态
        task_response = EvaluationResponse(
            task_id=task_id,
            status=TaskStatusEnum.PENDING
        )
        
        active_evaluation_tasks[task_id] = task_response
        
        # 在后台执行评测
        background_tasks.add_task(
            execute_enhanced_evaluation,
            task_id,
            request
        )
        
        return {"task_id": task_id, "status": "started"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启动评测失败: {str(e)}")

# ============================================================
# 任务状态查询接口
# ============================================================

@router.get("/task/{task_id}")
async def get_task_status(task_id: str):
    """获取任务状态"""
    if task_id not in active_react_tasks:
        raise HTTPException(status_code=404, detail="任务未找到")
    
    return active_react_tasks[task_id].dict()


@router.get("/evaluation/{task_id}")
async def get_evaluation_status(task_id: str):
    """获取评测任务状态"""
    if task_id not in active_evaluation_tasks:
        raise HTTPException(status_code=404, detail="评测任务未找到")
    
    return active_evaluation_tasks[task_id].dict()


@router.get("/evaluation/datasets")
async def get_available_datasets():
    """获取可用的评测数据集列表"""
    try:
        from config.dataset_configs import DATASET_CONFIGS
        
        datasets = []
        for dataset_id, config in DATASET_CONFIGS.items():
            datasets.append({
                "id": dataset_id,
                "name": config["name"],
                "description": config.get("description", ""),
                "subjects": config.get("subjects", [])
            })
        
        return {"datasets": datasets}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取数据集列表失败: {str(e)}")


@router.get("/evaluation/models")
async def get_available_models():
    """获取可用的模型列表"""
    try:
        from config.model_prices import MODEL_PRICES
        
        models = []
        for model_id in MODEL_PRICES.keys():
            if model_id != "default":
                models.append({
                    "id": model_id,
                    "name": model_id.replace("-", " ").title(),
                    "supported": True
                })
        
        return {"models": models}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模型列表失败: {str(e)}")



@router.get("/config")
async def get_config():
    """获取系统配置"""
    try:
        from config.settings import get_settings
        settings = get_settings()
        
        return settings.to_dict()
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/config")
async def update_config(config: Dict[str, Any]):
    """更新系统配置"""
    try:
        from config.settings import get_settings
        
        settings = get_settings()
        
        # 更新API配置
        if "api" in config:
            api_config = config["api"]
            if "base_url" in api_config:
                settings.api.base_url = api_config["base_url"]
                # 确保base_url在base_urls列表中
                if api_config["base_url"] not in settings.api.base_urls:
                    settings.api.base_urls.insert(0, api_config["base_url"])
            if "api_key" in api_config:
                settings.api.api_key = api_config["api_key"]
            if "timeout" in api_config:
                settings.api.timeout = api_config["timeout"]
            if "retry_count" in api_config:
                settings.api.retry_count = api_config["retry_count"]
        
        # 更新缓存配置
        if "cache" in config:
            cache_config = config["cache"]
            for key, value in cache_config.items():
                if hasattr(settings.cache, key):
                    setattr(settings.cache, key, value)
        

        
        # 更新并发配置
        if "concurrency" in config:
            concurrency_config = config["concurrency"]
            for key, value in concurrency_config.items():
                if hasattr(settings.concurrency, key):
                    setattr(settings.concurrency, key, value)
        
        # 更新Web配置
        if "web" in config:
            web_config = config["web"]
            for key, value in web_config.items():
                if hasattr(settings.web, key):
                    setattr(settings.web, key, value)
        
        return {"message": "配置已更新", "config": settings.to_dict()}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



# ============================================================
# 异步执行函数
# ============================================================

async def execute_enhanced_evaluation(task_id: str, request: EvaluationRequest):
    """执行增强版模型评测任务"""
    try:
        # 更新任务状态为运行中
        active_evaluation_tasks[task_id].status = TaskStatusEnum.RUNNING
        
        # 设置环境变量（使用请求中的API密钥）
        import os
        os.environ["OPENAI_API_KEY"] = request.api_key
        
        # 获取配置
        settings = get_settings()
        base_url = settings.api.base_url
        os.environ["OPENAI_API_BASE_URL"] = base_url
        
        # 执行增强版多数据集评测
        results = run_eval_enhanced(
            datasets=request.datasets,
            model=request.model,
            total_budget_usd=request.budget_usd,
            price_per_1k_tokens=request.price_per_1k_tokens,
            batch_size=request.batch_size,
            max_workers=request.max_workers
        )
        
        # 构建评测结果
        all_results = {}
        for dataset, result in results["all_results"].items():
            if "error" not in result:
                all_results[dataset] = EvaluationResult(
                    dataset=dataset,
                    dataset_name=result["dataset_name"],
                    accuracy=result["accuracy"],
                    n_samples=result["n_samples"],
                    cost_usd=result["cost_usd"],
                    total_tokens=result["total_tokens"],
                    per_subject=result.get("per_subject")
                )
        
        # 构建汇总结果
        summary = EvaluationSummary(
            model=request.model,
            total_cost=results["total_cost"],
            total_samples=results["total_samples"],
            weighted_avg_accuracy=results["weighted_avg_accuracy"],
            successful_evals=results["successful_evals"],
            failed_evals=results["failed_evals"],
            all_results=all_results
        )
        
        # 更新任务状态为完成
        active_evaluation_tasks[task_id].status = TaskStatusEnum.COMPLETED
        active_evaluation_tasks[task_id].summary = summary
        
    except Exception as e:
        # 标记任务失败
        active_evaluation_tasks[task_id].status = TaskStatusEnum.FAILED
        active_evaluation_tasks[task_id].error = str(e)


# ============================================================
# 辅助API端点
# ============================================================

# 客户端管理API端点
@router.get("/client/stats")
async def get_client_stats():
    """获取客户端管理器统计信息"""
    manager = get_client_manager()
    return manager.get_stats()

@router.post("/client/clear")
async def clear_all_clients():
    """清除所有客户端实例"""
    manager = get_client_manager()
    manager.clear_all()
    return {"status": "success", "message": "所有客户端已清除"}

def register_react_api(app):
    """注册React API路由"""
    app.include_router(router)