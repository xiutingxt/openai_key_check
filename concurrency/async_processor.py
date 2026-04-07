"""
异步处理器
提供高效的并发处理和任务调度功能
"""

import asyncio
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable, Dict, List, Optional, Union, AsyncGenerator
from dataclasses import dataclass, field
from datetime import datetime
import threading
from functools import wraps

try:
    from cache.cache_manager import get_cache_manager
except ImportError:
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    from cache.cache_manager import get_cache_manager


@dataclass
class TaskResult:
    """任务结果"""
    task_id: str
    success: bool
    result: Any = None
    error: Optional[Exception] = None
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    duration: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.end_time is None:
            self.end_time = time.time()
        if self.duration is None:
            self.duration = self.end_time - self.start_time


@dataclass
class BatchTask:
    """批量任务"""
    tasks: List[Callable]
    args_list: List[tuple] = field(default_factory=list)
    kwargs_list: List[dict] = field(default_factory=list)
    task_ids: List[str] = field(default_factory=list)
    max_concurrency: int = 10
    timeout: Optional[float] = None
    retry_count: int = 0
    retry_delay: float = 1.0


class AsyncProcessor:
    """异步处理器"""
    
    def __init__(self, max_workers: int = 20, timeout: float = 300.0):
        self.max_workers = max_workers
        self.timeout = timeout
        self.cache = get_cache_manager()
        
        # 线程池
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        
        # 任务统计
        self.task_stats = {
            'total_tasks': 0,
            'successful_tasks': 0,
            'failed_tasks': 0,
            'total_duration': 0.0
        }
        self._stats_lock = threading.Lock()
    
    async def execute_task(self, 
                          func: Callable, 
                          *args, 
                          task_id: Optional[str] = None,
                          use_cache: bool = True,
                          cache_ttl: int = 3600,
                          **kwargs) -> TaskResult:
        """执行单个任务"""
        if task_id is None:
            task_id = f"task_{int(time.time() * 1000000)}"
        
        start_time = time.time()
        
        # 尝试从缓存获取结果
        if use_cache:
            cache_key = f"task_{func.__name__}_{self.cache.generate_cache_key(*args, **kwargs)}"
            cached_result = self.cache.get(cache_key)
            if cached_result is not None:
                return TaskResult(
                    task_id=task_id,
                    success=True,
                    result=cached_result,
                    start_time=start_time,
                    end_time=time.time()
                )
        
        try:
            # 执行任务
            if asyncio.iscoroutinefunction(func):
                result = await asyncio.wait_for(func(*args, **kwargs), timeout=self.timeout)
            else:
                result = await asyncio.get_event_loop().run_in_executor(
                    self.executor, func, *args, **kwargs
                )
            
            end_time = time.time()
            duration = end_time - start_time
            
            # 缓存结果
            if use_cache:
                self.cache.set(cache_key, result, cache_ttl)
            
            # 更新统计
            self._update_stats(True, duration)

            
            return TaskResult(
                task_id=task_id,
                success=True,
                result=result,
                start_time=start_time,
                end_time=end_time,
                duration=duration
            )
            
        except Exception as e:
            end_time = time.time()
            duration = end_time - start_time
            
            # 更新统计
            self._update_stats(False, duration)
            
            # 记录错误日志

            
            return TaskResult(
                task_id=task_id,
                success=False,
                error=e,
                start_time=start_time,
                end_time=end_time,
                duration=duration
            )
    
    async def execute_batch(self, 
                          batch_task: BatchTask) -> List[TaskResult]:
        """执行批量任务"""
        # 确保参数列表长度匹配
        n_tasks = len(batch_task.tasks)
        if not batch_task.args_list:
            batch_task.args_list = [() for _ in range(n_tasks)]
        if not batch_task.kwargs_list:
            batch_task.kwargs_list = [{} for _ in range(n_tasks)]
        if not batch_task.task_ids:
            batch_task.task_ids = [f"task_{i}_{int(time.time())}" for i in range(n_tasks)]
        
        # 创建信号量控制并发数
        semaphore = asyncio.Semaphore(batch_task.max_concurrency)
        
        async def execute_with_semaphore(task_func, args, kwargs, task_id):
            async with semaphore:
                return await self.execute_task(task_func, *args, task_id=task_id, **kwargs)
        
        # 创建所有任务
        tasks = [
            execute_with_semaphore(
                batch_task.tasks[i],
                batch_task.args_list[i],
                batch_task.kwargs_list[i],
                batch_task.task_ids[i]
            )
            for i in range(n_tasks)
        ]
        
        # 执行所有任务
        start_time = time.time()
        
        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理异常结果
            processed_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    processed_results.append(TaskResult(
                        task_id=batch_task.task_ids[i],
                        success=False,
                        error=result
                    ))
                else:
                    processed_results.append(result)
            
            # 记录批量操作性能
            total_duration = time.time() - start_time
            successful_count = sum(1 for r in processed_results if r.success)
            
            return processed_results
            
        except Exception as e:
            raise
    
    async def execute_with_retry(self,
                                func: Callable,
                                *args,
                                max_retries: int = 3,
                                retry_delay: float = 1.0,
                                backoff_factor: float = 2.0,
                                **kwargs) -> TaskResult:
        """带重试的任务执行"""
        last_error = None
        
        for attempt in range(max_retries + 1):
            if attempt > 0:
                delay = retry_delay * (backoff_factor ** (attempt - 1))
                await asyncio.sleep(delay)
            
            result = await self.execute_task(func, *args, **kwargs)
            
            if result.success:
                return result
            else:
                last_error = result.error

        
        # 所有重试都失败了
        return TaskResult(
            task_id=result.task_id,
            success=False,
            error=last_error or Exception("所有重试都失败了")
        )
    
    async def process_stream(self,
                           data_stream: AsyncGenerator[Any, None],
                           processor_func: Callable,
                           max_concurrency: int = 5) -> AsyncGenerator[TaskResult, None]:
        """流式处理数据"""
        semaphore = asyncio.Semaphore(max_concurrency)
        
        async def process_item(item, index):
            async with semaphore:
                return await self.execute_task(
                    processor_func, 
                    item, 
                    task_id=f"stream_item_{index}"
                )
        
        async for index, item in data_stream:
            yield await process_item(item, index)
    
    def _update_stats(self, success: bool, duration: float):
        """更新任务统计"""
        with self._stats_lock:
            self.task_stats['total_tasks'] += 1
            self.task_stats['total_duration'] += duration
            
            if success:
                self.task_stats['successful_tasks'] += 1
            else:
                self.task_stats['failed_tasks'] += 1
    
    def get_stats(self) -> Dict[str, Any]:
        """获取处理统计"""
        with self._stats_lock:
            total = self.task_stats['total_tasks']
            success_rate = self.task_stats['successful_tasks'] / total if total > 0 else 0
            avg_duration = self.task_stats['total_duration'] / total if total > 0 else 0
            
            return {
                **self.task_stats,
                'success_rate': success_rate,
                'average_duration': avg_duration,
                'max_workers': self.max_workers
            }
    
    def shutdown(self):
        """关闭处理器"""
        self.executor.shutdown(wait=True)


class ConcurrentModelTester:
    """并发模型测试器"""
    
    def __init__(self, processor: AsyncProcessor):
        self.processor = processor
    
    async def test_models_concurrently(self,
                                     models: List[str],
                                     test_func: Callable,
                                     max_concurrency_per_model: int = 3) -> Dict[str, List[TaskResult]]:
        """并发测试多个模型"""
        tasks = []
        task_ids = []
        
        # 为每个模型创建测试任务
        for model in models:
            for i in range(max_concurrency_per_model):
                task_id = f"{model}_test_{i}"
                task_ids.append(task_id)
                tasks.append(test_func)
        
        # 准备参数
        args_list = [(model,) for model in models for _ in range(max_concurrency_per_model)]
        kwargs_list = [{'task_id': task_id} for task_id in task_ids]
        
        # 创建批量任务
        batch_task = BatchTask(
            tasks=tasks,
            args_list=args_list,
            kwargs_list=kwargs_list,
            task_ids=task_ids,
            max_concurrency=len(models) * max_concurrency_per_model
        )
        
        # 执行批量任务
        results = await self.processor.execute_batch(batch_task)
        
        # 按模型分组结果
        model_results = {}
        for i, result in enumerate(results):
            model = models[i // max_concurrency_per_model]
            if model not in model_results:
                model_results[model] = []
            model_results[model].append(result)
        
        return model_results
    
    async def compare_models_async(self,
                                  models: List[str],
                                  comparison_func: Callable) -> Dict[str, Any]:
        """异步比较模型"""
        comparison_tasks = []
        
        # 创建比较任务
        for i, model in enumerate(models):
            for j, reference_model in enumerate(models):
                if i != j:  # 不自己和自己比较
                    task_id = f"compare_{model}_vs_{reference_model}"
                    comparison_tasks.append(
                        self.processor.execute_task(
                            comparison_func,
                            model,
                            reference_model,
                            task_id=task_id
                        )
                    )
        
        # 等待所有比较任务完成
        comparison_results = await asyncio.gather(*comparison_tasks, return_exceptions=True)
        
        # 处理结果
        comparisons = {}
        for i, result in enumerate(comparison_results):
            if isinstance(result, TaskResult) and result.success:
                comparisons[result.task_id] = result.result
        
        return comparisons


# 装饰器：将同步函数转换为异步
def async_wrap(func):
    """将同步函数包装为异步函数"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, func, *args, **kwargs)
    return wrapper


# 全局异步处理器实例
_async_processor: Optional[AsyncProcessor] = None


def get_async_processor() -> AsyncProcessor:
    """获取全局异步处理器实例"""
    global _async_processor
    if _async_processor is None:
        _async_processor = AsyncProcessor()
    return _async_processor


# 便捷函数
async def run_concurrently(tasks: List[tuple], max_concurrency: int = 10) -> List[TaskResult]:
    """并发运行任务列表
    
    Args:
        tasks: 任务列表，每个元素为 (func, args, kwargs) 元组
        max_concurrency: 最大并发数
    
    Returns:
        任务结果列表
    """
    processor = get_async_processor()
    
    # 准备批量任务
    func_list = [task[0] for task in tasks]
    args_list = [task[1] if len(task) > 1 else () for task in tasks]
    kwargs_list = [task[2] if len(task) > 2 else {} for task in tasks]
    
    batch_task = BatchTask(
        tasks=func_list,
        args_list=args_list,
        kwargs_list=kwargs_list,
        max_concurrency=max_concurrency
    )
    
    return await processor.execute_batch(batch_task)