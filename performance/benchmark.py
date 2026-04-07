"""
性能测试工具
用于测试模型的速度和并发性能
"""

import time
import asyncio
import statistics
import threading
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, as_completed
from openai import OpenAI

from config.settings import get_settings
from exceptions.handlers import get_exception_handler


@dataclass
class SpeedTestResult:
    """速度测试结果"""
    model: str
    prompt: str
    response_time: float
    input_tokens: int
    output_tokens: int
    total_tokens: int
    tokens_per_second: float
    success: bool
    error: Optional[str] = None


@dataclass
class ConcurrencyTestResult:
    """并发测试结果"""
    model: str
    concurrent_requests: int
    total_requests: int
    successful_requests: int
    failed_requests: int
    average_response_time: float
    min_response_time: float
    max_response_time: float
    total_time: float
    requests_per_second: float
    errors: List[str] = field(default_factory=list)


@dataclass
class PerformanceMetrics:
    """性能指标"""
    model: str
    speed_results: List[SpeedTestResult] = field(default_factory=list)
    concurrency_results: List[ConcurrencyTestResult] = field(default_factory=list)
    average_speed: float = 0.0
    peak_concurrency: int = 0
    stability_score: float = 0.0


class PerformanceBenchmark:
    """性能基准测试器"""
    
    def __init__(self, client: OpenAI):
        self.client = client
        self.settings = get_settings()
        self.exception_handler = get_exception_handler()
        self.logger = __import__('logging').getLogger(__name__)
    
    def measure_speed(self, 
                      model: str, 
                      test_prompts: Optional[List[str]] = None,
                      rounds: Optional[int] = None) -> List[SpeedTestResult]:
        """
        测量模型响应速度
        
        Args:
            model: 模型名称
            test_prompts: 测试提示词列表
            rounds: 测试轮数
            
        Returns:
            速度测试结果列表
        """
        if test_prompts is None:
            test_prompts = list(self.settings.test.test_prompts.values())
        
        if rounds is None:
            rounds = self.settings.performance.speed_test_rounds
        
        self.logger.info(f"开始速度测试: {model}, 轮数: {rounds}")
        
        results = []
        
        for round_num in range(rounds):
            for i, prompt in enumerate(test_prompts):
                try:
                    result = self._single_speed_test(model, prompt)
                    results.append(result)
                    
                    self.logger.debug(
                        f"轮次 {round_num + 1}/{rounds}, "
                        f"提示 {i + 1}/{len(test_prompts)}, "
                        f"响应时间: {result.response_time:.2f}s, "
                        f"速度: {result.tokens_per_second:.2f} tokens/s"
                    )
                    
                except Exception as e:
                    error_info = self.exception_handler.handle_exception(e, {
                        "model": model,
                        "prompt": prompt[:50] + "...",
                        "round": round_num,
                        "test_type": "speed"
                    })
                    
                    result = SpeedTestResult(
                        model=model,
                        prompt=prompt,
                        response_time=0.0,
                        input_tokens=0,
                        output_tokens=0,
                        total_tokens=0,
                        tokens_per_second=0.0,
                        success=False,
                        error=str(e)
                    )
                    results.append(result)
        
        self.logger.info(f"速度测试完成，成功: {sum(1 for r in results if r.success)}/{len(results)}")
        return results
    
    def test_concurrency(self, 
                         model: str, 
                         concurrent_requests: Optional[int] = None,
                         total_requests: Optional[int] = None) -> ConcurrencyTestResult:
        """
        测试模型并发性能
        
        Args:
            model: 模型名称
            concurrent_requests: 并发请求数
            total_requests: 总请求数
            
        Returns:
            并发测试结果
        """
        if concurrent_requests is None:
            concurrent_requests = self.settings.performance.concurrency_test_requests
        
        if total_requests is None:
            total_requests = concurrent_requests * 2  # 默认执行2轮
        
        self.logger.info(f"开始并发测试: {model}, 并发数: {concurrent_requests}, 总请求数: {total_requests}")
        
        # 准备测试提示词
        test_prompts = list(self.settings.test.test_prompts.values())
        prompt_cycle = (test_prompts * ((total_requests // len(test_prompts)) + 1))[:total_requests]
        
        start_time = time.time()
        results = []
        errors = []
        
        with ThreadPoolExecutor(max_workers=concurrent_requests) as executor:
            # 提交所有任务
            future_to_index = {
                executor.submit(self._single_speed_test, model, prompt): i 
                for i, prompt in enumerate(prompt_cycle)
            }
            
            # 收集结果
            for future in as_completed(future_to_index):
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    errors.append(str(e))
                    self.logger.error(f"并发请求失败: {e}")
        
        total_time = time.time() - start_time
        successful_results = [r for r in results if r.success]
        failed_results = [r for r in results if not r.success]
        
        # 计算统计信息
        response_times = [r.response_time for r in successful_results]
        
        concurrency_result = ConcurrencyTestResult(
            model=model,
            concurrent_requests=concurrent_requests,
            total_requests=total_requests,
            successful_requests=len(successful_results),
            failed_requests=len(failed_results),
            average_response_time=statistics.mean(response_times) if response_times else 0.0,
            min_response_time=min(response_times) if response_times else 0.0,
            max_response_time=max(response_times) if response_times else 0.0,
            total_time=total_time,
            requests_per_second=len(successful_results) / total_time if total_time > 0 else 0.0,
            errors=errors
        )
        
        self.logger.info(
            f"并发测试完成，成功率: {len(successful_results)}/{total_requests} "
            f"({len(successful_results)/total_requests*100:.1f}%), "
            f"RPS: {concurrency_result.requests_per_second:.2f}"
        )
        
        return concurrency_result
    
    def run_comprehensive_benchmark(self, 
                                   models: List[str],
                                   include_speed_test: bool = True,
                                   include_concurrency_test: bool = True) -> Dict[str, PerformanceMetrics]:
        """
        运行综合性能基准测试
        
        Args:
            models: 要测试的模型列表
            include_speed_test: 是否包含速度测试
            include_concurrency_test: 是否包含并发测试
            
        Returns:
            模型性能指标字典
        """
        self.logger.info(f"开始综合性能基准测试，模型: {models}")
        
        results = {}
        
        for model in models:
            self.logger.info(f"测试模型: {model}")
            metrics = PerformanceMetrics(model=model)
            
            # 速度测试
            if include_speed_test:
                speed_results = self.measure_speed(model)
                metrics.speed_results = speed_results
                
                # 计算平均速度
                successful_speeds = [r.tokens_per_second for r in speed_results if r.success]
                metrics.average_speed = statistics.mean(successful_speeds) if successful_speeds else 0.0
            
            # 并发测试
            if include_concurrency_test:
                # 测试不同并发级别
                concurrency_levels = [1, 5, 10, 20]
                for level in concurrency_levels:
                    try:
                        concurrency_result = self.test_concurrency(model, concurrent_requests=level)
                        metrics.concurrency_results.append(concurrency_result)
                        
                        # 更新峰值并发
                        if concurrency_result.successful_requests > 0:
                            metrics.peak_concurrency = max(metrics.peak_concurrency, level)
                    
                    except Exception as e:
                        self.logger.error(f"并发级别 {level} 测试失败: {e}")
            
            # 计算稳定性分数
            metrics.stability_score = self._calculate_stability_score(metrics)
            
            results[model] = metrics
            
            self.logger.info(f"模型 {model} 测试完成，稳定性分数: {metrics.stability_score:.2f}")
        
        self.logger.info("综合性能基准测试完成")
        return results
    
    def compare_model_performance(self, 
                                 models: List[str],
                                 test_prompts: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        对比多个模型的性能
        
        Args:
            models: 要对比的模型列表
            test_prompts: 测试提示词列表
            
        Returns:
            性能对比结果
        """
        self.logger.info(f"开始模型性能对比: {models}")
        
        # 运行基准测试
        benchmark_results = self.run_comprehensive_benchmark(models, test_prompts=test_prompts)
        
        # 生成对比报告
        comparison = {
            "models": models,
            "test_time": time.time(),
            "individual_results": {},
            "performance_ranking": [],
            "summary": {}
        }
        
        # 收集各模型数据
        model_data = {}
        for model, metrics in benchmark_results.items():
            successful_speeds = [r.tokens_per_second for r in metrics.speed_results if r.success]
            successful_concurrency = [r.requests_per_second for r in metrics.concurrency_results if r.successful_requests > 0]
            
            model_data[model] = {
                "average_speed": statistics.mean(successful_speeds) if successful_speeds else 0.0,
                "speed_consistency": statistics.stdev(successful_speeds) if len(successful_speeds) > 1 else 0.0,
                "peak_rps": max(successful_concurrency) if successful_concurrency else 0.0,
                "stability_score": metrics.stability_score,
                "success_rate_speed": len(successful_speeds) / len(metrics.speed_results) if metrics.speed_results else 0.0,
                "success_rate_concurrency": len([r for r in metrics.concurrency_results if r.successful_requests > 0]) / len(metrics.concurrency_results) if metrics.concurrency_results else 0.0
            }
            
            comparison["individual_results"][model] = {
                "speed_results": len(metrics.speed_results),
                "concurrency_results": len(metrics.concurrency_results),
                "average_speed": model_data[model]["average_speed"],
                "stability_score": metrics.stability_score
            }
        
        # 性能排名（按综合得分）
        def calculate_score(data):
            return (
                data["average_speed"] * 0.4 +
                data["peak_rps"] * 0.3 +
                data["stability_score"] * 0.2 +
                (data["success_rate_speed"] + data["success_rate_concurrency"]) / 2 * 0.1
            )
        
        ranked_models = sorted(
            [(model, calculate_score(data)) for model, data in model_data.items()],
            key=lambda x: x[1],
            reverse=True
        )
        
        comparison["performance_ranking"] = [
            {"model": model, "score": score, "rank": i + 1}
            for i, (model, score) in enumerate(ranked_models)
        ]
        
        # 汇总统计
        all_speeds = [data["average_speed"] for data in model_data.values()]
        all_stability = [data["stability_score"] for data in model_data.values()]
        
        comparison["summary"] = {
            "fastest_model": ranked_models[0][0] if ranked_models else None,
            "most_stable_model": max(model_data.items(), key=lambda x: x[1]["stability_score"])[0] if model_data else None,
            "average_speed_across_models": statistics.mean(all_speeds) if all_speeds else 0.0,
            "average_stability_across_models": statistics.mean(all_stability) if all_stability else 0.0
        }
        
        self.logger.info(f"性能对比完成，最佳模型: {comparison['summary']['fastest_model']}")
        return comparison
    
    def _single_speed_test(self, model: str, prompt: str) -> SpeedTestResult:
        """单次速度测试"""
        start_time = time.time()
        
        response = self.client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "你是一个AI助手。"},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=0.7
        )
        
        end_time = time.time()
        response_time = end_time - start_time
        
        # 获取token使用情况
        usage = response.usage
        input_tokens = usage.prompt_tokens if usage else 0
        output_tokens = usage.completion_tokens if usage else 0
        total_tokens = usage.total_tokens if usage else 0
        
        # 计算tokens per second
        tokens_per_second = total_tokens / response_time if response_time > 0 else 0.0
        
        return SpeedTestResult(
            model=model,
            prompt=prompt,
            response_time=response_time,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            tokens_per_second=tokens_per_second,
            success=True
        )
    
    def _calculate_stability_score(self, metrics: PerformanceMetrics) -> float:
        """计算稳定性分数"""
        score = 0.0
        
        # 速度稳定性 (0-0.4)
        successful_speeds = [r.tokens_per_second for r in metrics.speed_results if r.success]
        if len(successful_speeds) > 1:
            speed_cv = statistics.stdev(successful_speeds) / statistics.mean(successful_speeds)
            score += max(0, 0.4 - speed_cv)  # 变异系数越小，分数越高
        elif len(successful_speeds) == 1:
            score += 0.2
        
        # 成功率 (0-0.3)
        speed_success_rate = len(successful_speeds) / len(metrics.speed_results) if metrics.speed_results else 0.0
        score += speed_success_rate * 0.3
        
        # 并发稳定性 (0-0.3)
        successful_concurrency = [r for r in metrics.concurrency_results if r.successful_requests > 0]
        if successful_concurrency:
            concurrency_success_rate = len(successful_concurrency) / len(metrics.concurrency_results)
            score += concurrency_success_rate * 0.3
        
        return min(score, 1.0)


if __name__ == "__main__":
    # 测试性能基准测试器
    from factories.client_factory import create_default_client
    
    client = create_default_client()
    if client:
        benchmark = PerformanceBenchmark(client)
        
        # 测试单个模型速度
        speed_results = benchmark.measure_speed("gpt-4o", rounds=2)
        print(f"速度测试结果: {len(speed_results)} 个测试")
        
        # 测试并发性能
        concurrency_result = benchmark.test_concurrency("gpt-4o", concurrent_requests=5)
        print(f"并发测试结果: {concurrency_result.successful_requests}/{concurrency_result.total_requests}")
        
        # 综合基准测试
        models = ["gpt-4o", "gpt-3.5-turbo"]
        benchmark_results = benchmark.run_comprehensive_benchmark(models)
        print(f"基准测试完成: {len(benchmark_results)} 个模型")
    else:
        print("无法创建客户端")