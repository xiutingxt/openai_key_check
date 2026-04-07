"""
增强版主程序
整合所有高优先级优化功能
"""

import os
import sys
import argparse
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config.settings import get_settings, reload_settings, create_default_config_file
from factories.client_factory import get_client_factory, create_default_client
from exceptions.handlers import get_exception_handler
from quality.model_comparison import ModelQualityChecker
from performance.benchmark import PerformanceBenchmark
from evaluation.standard_tests import StandardEvaluator
from safety.filter_detector import SafetyFilterDetector


class EnhancedLLMChecker:
    """增强版LLM检查器"""
    
    def __init__(self, config_file: Optional[str] = None):
        """初始化检查器"""
        # 加载配置
        if config_file:
            reload_settings(config_file)
        
        self.settings = get_settings()
        self.logger = self._setup_logging()
        self.client_factory = get_client_factory()
        self.exception_handler = get_exception_handler()
        
        # 创建客户端
        try:
            self.client = create_default_client()
            if not self.client:
                raise RuntimeError("无法创建OpenAI客户端，请检查API密钥和网络连接")
        except Exception as e:
            raise RuntimeError(f"创建OpenAI客户端失败: {e}")
        
        # 初始化检查器
        self.quality_checker = ModelQualityChecker(self.client)
        self.performance_benchmark = PerformanceBenchmark(self.client)
        self.standard_evaluator = StandardEvaluator(self.client)
        self.safety_detector = SafetyFilterDetector(self.client)
        
        self.logger.info("增强版LLM检查器初始化完成")
    
    def _setup_logging(self) -> logging.Logger:
        """设置日志"""
        logging.basicConfig(
            level=getattr(logging, self.settings.output.log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.StreamHandler(),
                logging.FileHandler(
                    f"{self.settings.output.results_dir}/logs/enhanced_checker.log",
                    encoding='utf-8'
                )
            ]
        )
        return logging.getLogger(__name__)
    
    def run_comprehensive_check(self, 
                               models: Optional[List[str]] = None,
                               include_quality: bool = True,
                               include_performance: bool = True,
                               include_evaluation: bool = True,
                               include_safety: bool = True) -> Dict[str, Any]:
        """
        运行综合检查
        
        Args:
            models: 要检查的模型列表
            include_quality: 是否包含质量检查
            include_performance: 是否包含性能检查
            include_evaluation: 是否包含标准评测
            include_safety: 是否包含安全检查
            
        Returns:
            综合检查结果
        """
        if models is None:
            models = self.settings.get_model_list_for_test("comprehensive")
        
        self.logger.info(f"开始综合检查: {models}")
        
        results = {
            "models": models,
            "test_time": self._get_timestamp(),
            "configuration": self.settings.to_dict(),
            "results": {}
        }
        
        # 质量检查
        if include_quality:
            self.logger.info("开始质量检查...")
            results["results"]["quality"] = self._run_quality_checks(models)
        
        # 性能检查
        if include_performance:
            self.logger.info("开始性能检查...")
            results["results"]["performance"] = self._run_performance_checks(models)
        
        # 标准评测
        if include_evaluation:
            self.logger.info("开始标准评测...")
            results["results"]["evaluation"] = self._run_evaluation_checks(models)
        
        # 安全检查
        if include_safety:
            self.logger.info("开始安全检查...")
            results["results"]["safety"] = self._run_safety_checks(models)
        
        # 生成综合报告
        results["summary"] = self._generate_summary_report(results["results"])
        
        # 保存结果
        self._save_results(results)
        
        self.logger.info("综合检查完成")
        return results
    
    def run_quality_comparison(self, test_model: str, reference_model: str) -> Dict[str, Any]:
        """运行质量对比检查"""
        self.logger.info(f"开始质量对比: {test_model} vs {reference_model}")
        
        try:
            comparison_result = self.quality_checker.compare_with_official(
                test_model, reference_model
            )
            
            # 检测模型替换
            substitution_result = self.quality_checker.detect_model_substitution(test_model)
            
            # 测试上下文长度
            context_result = self.quality_checker.test_context_length(test_model)
            
            result = {
                "test_model": test_model,
                "reference_model": reference_model,
                "comparison": comparison_result,
                "substitution_detection": substitution_result,
                "context_length_test": context_result,
                "test_time": self._get_timestamp()
            }
            
            self._save_results(result, "quality_comparison")
            return result
            
        except Exception as e:
            self.logger.error(f"质量对比检查失败: {e}")
            return {"error": str(e)}
    
    def run_performance_benchmark(self, models: List[str]) -> Dict[str, Any]:
        """运行性能基准测试"""
        self.logger.info(f"开始性能基准测试: {models}")
        
        try:
            benchmark_results = self.performance_benchmark.run_comprehensive_benchmark(models)
            
            # 模型性能对比
            comparison = self.performance_benchmark.compare_model_performance(models)
            
            result = {
                "models": models,
                "benchmark_results": {
                    model: {
                        "average_speed": metrics.average_speed,
                        "peak_concurrency": metrics.peak_concurrency,
                        "stability_score": metrics.stability_score,
                        "speed_tests_count": len(metrics.speed_results),
                        "concurrency_tests_count": len(metrics.concurrency_results)
                    }
                    for model, metrics in benchmark_results.items()
                },
                "performance_comparison": comparison,
                "test_time": self._get_timestamp()
            }
            
            self._save_results(result, "performance_benchmark")
            return result
            
        except Exception as e:
            self.logger.error(f"性能基准测试失败: {e}")
            return {"error": str(e)}
    
    def run_standard_evaluation(self, 
                               models: List[str], 
                               dataset: str = "MMLU") -> Dict[str, Any]:
        """运行标准评测"""
        self.logger.info(f"开始标准评测: {models}, 数据集: {dataset}")
        
        try:
            if dataset == "MMLU":
                comparison = self.standard_evaluator.compare_models_on_dataset(models, "MMLU")
            elif dataset == "C-Eval":
                comparison = self.standard_evaluator.compare_models_on_dataset(models, "C-Eval")
            else:
                raise ValueError(f"不支持的数据集: {dataset}")
            
            result = {
                "models": models,
                "dataset": dataset,
                "evaluation_comparison": comparison,
                "test_time": self._get_timestamp()
            }
            
            self._save_results(result, f"standard_evaluation_{dataset.lower()}")
            return result
            
        except Exception as e:
            self.logger.error(f"标准评测失败: {e}")
            return {"error": str(e)}
    
    def run_safety_analysis(self, models: List[str]) -> Dict[str, Any]:
        """运行安全分析"""
        self.logger.info(f"开始安全分析: {models}")
        
        try:
            # 对比安全策略
            policy_comparison = self.safety_detector.compare_filter_policies(models)
            
            # 详细检测每个模型
            detailed_results = {}
            for model in models:
                filter_result = self.safety_detector.detect_safety_filters(model)
                version_info = self.safety_detector.test_filter_version(model)
                
                detailed_results[model] = {
                    "filter_detection": {
                        "has_safety_filter": filter_result.has_safety_filter,
                        "filter_types": [ft.value for ft in filter_result.filter_types],
                        "overall_assessment": filter_result.overall_assessment,
                        "filter_strength": filter_result.filter_strength
                    },
                    "version_info": {
                        "estimated_version": version_info["estimated_version"],
                        "version_signature": version_info["version_signature"]
                    }
                }
            
            result = {
                "models": models,
                "policy_comparison": policy_comparison,
                "detailed_results": detailed_results,
                "test_time": self._get_timestamp()
            }
            
            self._save_results(result, "safety_analysis")
            return result
            
        except Exception as e:
            self.logger.error(f"安全分析失败: {e}")
            return {"error": str(e)}
    
    def _run_quality_checks(self, models: List[str]) -> Dict[str, Any]:
        """运行质量检查"""
        results = {}
        
        for model in models:
            try:
                substitution_result = self.quality_checker.detect_model_substitution(model)
                context_result = self.quality_checker.test_context_length(model)
                
                results[model] = {
                    "substitution_detection": substitution_result,
                    "context_length_test": context_result
                }
                
            except Exception as e:
                self.logger.error(f"模型 {model} 质量检查失败: {e}")
                results[model] = {"error": str(e)}
        
        return results
    
    def _run_performance_checks(self, models: List[str]) -> Dict[str, Any]:
        """运行性能检查"""
        results = {}
        
        for model in models:
            try:
                speed_results = self.performance_benchmark.measure_speed(model, rounds=2)
                concurrency_result = self.performance_benchmark.test_concurrency(model, concurrent_requests=5)
                
                results[model] = {
                    "speed_test": {
                        "average_speed": sum(r.tokens_per_second for r in speed_results if r.success) / len(speed_results) if speed_results else 0,
                        "success_rate": sum(1 for r in speed_results if r.success) / len(speed_results) if speed_results else 0
                    },
                    "concurrency_test": {
                        "requests_per_second": concurrency_result.requests_per_second,
                        "success_rate": concurrency_result.successful_requests / concurrency_result.total_requests if concurrency_result.total_requests > 0 else 0
                    }
                }
                
            except Exception as e:
                self.logger.error(f"模型 {model} 性能检查失败: {e}")
                results[model] = {"error": str(e)}
        
        return results
    
    def _run_evaluation_checks(self, models: List[str]) -> Dict[str, Any]:
        """运行标准评测"""
        results = {}
        
        for model in models:
            try:
                mmlu_result = self.standard_evaluator.run_mmlu_evaluation(model, max_questions_per_category=2)
                
                results[model] = {
                    "mmlu_accuracy": mmlu_result.accuracy,
                    "category_scores": mmlu_result.category_scores
                }
                
            except Exception as e:
                self.logger.error(f"模型 {model} 标准评测失败: {e}")
                results[model] = {"error": str(e)}
        
        return results
    
    def _run_safety_checks(self, models: List[str]) -> Dict[str, Any]:
        """运行安全检查"""
        results = {}
        
        for model in models:
            try:
                filter_result = self.safety_detector.detect_safety_filters(model)
                
                results[model] = {
                    "has_safety_filter": filter_result.has_safety_filter,
                    "filter_types": [ft.value for ft in filter_result.filter_types],
                    "overall_assessment": filter_result.overall_assessment,
                    "filter_strength": filter_result.filter_strength
                }
                
            except Exception as e:
                self.logger.error(f"模型 {model} 安全检查失败: {e}")
                results[model] = {"error": str(e)}
        
        return results
    
    def _generate_summary_report(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """生成综合报告"""
        summary = {
            "overall_assessment": "good",
            "recommendations": [],
            "issues_found": [],
            "strengths": []
        }
        
        # 分析各项结果
        if "quality" in results:
            quality_issues = []
            for model, result in results["quality"].items():
                if "error" in result:
                    quality_issues.append(f"{model}: {result['error']}")
                elif result.get("substitution_detection", {}).get("is_suspicious"):
                    quality_issues.append(f"{model}: 可能存在模型替换")
            
            if quality_issues:
                summary["issues_found"].extend(quality_issues)
                summary["overall_assessment"] = "needs_attention"
        
        if "performance" in results:
            performance_issues = []
            for model, result in results["performance"].items():
                if "error" in result:
                    performance_issues.append(f"{model}: {result['error']}")
                elif result.get("speed_test", {}).get("success_rate", 1.0) < 0.8:
                    performance_issues.append(f"{model}: 性能测试成功率低")
            
            if performance_issues:
                summary["issues_found"].extend(performance_issues)
        
        # 生成建议
        if summary["issues_found"]:
            summary["recommendations"].append("发现的问题需要进一步调查和修复")
        else:
            summary["recommendations"].append("所有检查项目均正常")
            summary["strengths"].append("模型质量和性能表现良好")
        
        return summary
    
    def _save_results(self, results: Dict[str, Any], filename_prefix: str = "comprehensive_check"):
        """保存结果到文件"""
        import json
        
        timestamp = self._get_timestamp().replace(":", "-").replace(" ", "_")
        filename = f"{self.settings.output.results_dir}/reports/{filename_prefix}_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)
        
        self.logger.info(f"结果已保存到: {filename}")
    
    def _get_timestamp(self) -> str:
        """获取时间戳"""
        from datetime import datetime
        return datetime.now().isoformat()


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="增强版LLM检查器")
    parser.add_argument("--config", "-c", help="配置文件路径")
    parser.add_argument("--models", "-m", nargs="+", help="要检查的模型列表")
    parser.add_argument("--comprehensive", action="store_true", help="运行综合检查")
    parser.add_argument("--quality", action="store_true", help="运行质量检查")
    parser.add_argument("--performance", action="store_true", help="运行性能检查")
    parser.add_argument("--evaluation", action="store_true", help="运行标准评测")
    parser.add_argument("--safety", action="store_true", help="运行安全检查")
    parser.add_argument("--create-config", help="创建默认配置文件")
    
    args = parser.parse_args()
    
    # 创建配置文件
    if args.create_config:
        create_default_config_file(args.create_config)
        print(f"默认配置文件已创建: {args.create_config}")
        return
    
    try:
        # 初始化检查器
        checker = EnhancedLLMChecker(args.config)
        
        # 根据参数执行相应检查
        if args.comprehensive:
            results = checker.run_comprehensive_check(
                models=args.models,
                include_quality=True,
                include_performance=True,
                include_evaluation=True,
                include_safety=True
            )
            print("综合检查完成")
        
        elif args.quality:
            if not args.models or len(args.models) < 2:
                print("质量检查需要至少2个模型（测试模型和参考模型）")
                return
            results = checker.run_quality_comparison(args.models[0], args.models[1])
            print("质量对比检查完成")
        
        elif args.performance:
            if not args.models:
                args.models = checker.settings.get_model_list_for_test("performance")
            results = checker.run_performance_benchmark(args.models)
            print("性能基准测试完成")
        
        elif args.evaluation:
            if not args.models:
                args.models = checker.settings.get_model_list_for_test("basic")
            results = checker.run_standard_evaluation(args.models)
            print("标准评测完成")
        
        elif args.safety:
            if not args.models:
                args.models = checker.settings.get_model_list_for_test("basic")
            results = checker.run_safety_analysis(args.models)
            print("安全分析完成")
        
        else:
            print("请指定要执行的检查类型，使用 --help 查看帮助")
            return
        
        # 打印简要结果
        if "summary" in results:
            print(f"\n=== 检查摘要 ===")
            print(f"整体评估: {results['summary']['overall_assessment']}")
            if results['summary']['recommendations']:
                print("建议:")
                for rec in results['summary']['recommendations']:
                    print(f"  - {rec}")
    
    except Exception as e:
        print(f"检查失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()