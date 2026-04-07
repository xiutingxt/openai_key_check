"""
ChatCompletion参数检查器 - 模块化版本
"""

import json
import time
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, Any

from openai import OpenAI

from config.const import Prompts
from tools.check_models.chat_completion.basic_params import (
    LogProbsChecker, TemperatureChecker, TopPChecker, FrequencyPenaltyChecker
)
from tools.check_models.chat_completion.token_params import TokenLimitChecker
from tools.check_models.chat_completion.advanced_params import (
    MultiResponseChecker, ReasoningEffortChecker, ResponseFormatChecker,
    ServiceTierChecker, StreamChecker, VerbosityChecker
)

# 配置日志
logger = logging.getLogger(__name__)


class ParameterCheckManager:
    """参数检查管理器 - 兼容BaseCheckProcess"""
    
    def __init__(self, client: OpenAI):
        self.client = client
        self.checkers = {
            'logprobs': LogProbsChecker(client, ""),
            'frequency_penalty': FrequencyPenaltyChecker(client, ""),
            'token_limit': TokenLimitChecker(client, ""),
            'multi_response': MultiResponseChecker(client, ""),
            'reasoning_effort': ReasoningEffortChecker(client, ""),
            'response_format': ResponseFormatChecker(client, ""),
            'service_tier': ServiceTierChecker(client, ""),
            'stream': StreamChecker(client, ""),
            'temperature': TemperatureChecker(client, ""),
            'top_p': TopPChecker(client, ""),
            'verbosity': VerbosityChecker(client, "")
        }
    
    def check_all_parameters(self, model: str) -> Dict[str, bool]:
        """检查所有参数，返回检查结果"""
        results = {}
        for name, checker in self.checkers.items():
            logger.info(f"=== Checking {name} ===")
            try:
                results[name] = checker.execute()
            except Exception as e:
                logger.error(f"Error checking {name}: {e}")
                results[name] = False
        
        return results
    
    def check_parameter(self, model: str, parameter_name: str, **kwargs) -> bool:
        """检查单个参数"""
        if parameter_name not in self.checkers:
            logger.warning(f"Unknown parameter: {parameter_name}")
            return False
        
        checker = self.checkers[parameter_name]
        # 设置检查器的模型
        checker.model = model
        try:
            return checker.execute(**kwargs)
        except Exception as e:
            logger.error(f"Error checking {parameter_name}: {e}")
            return False


class ParameterCheckRunner:
    """参数检查运行器 - 串联所有检查流程"""
    
    def __init__(self, manager: ParameterCheckManager):
        self.manager = manager
    
    def run_sequential_checks(self, model: str, verbose: bool = True) -> Dict[str, bool]:
        """顺序执行所有参数检查"""
        if verbose:
            logger.info(f"Starting sequential parameter checks for model: {model}")
            logger.info("="*60)
        
        results = {}
        total_start_time = time.time()
        
        # 定义检查顺序 - 从基础到高级
        check_order = [
            'temperature',      # 基础参数
            'top_p',           # 基础参数
            'token_limit',     # token限制
            'logprobs',        # 概率输出
            'frequency_penalty', # 频率惩罚
            'response_format',  # 响应格式
            'stream',          # 流式输出
            'multi_response',  # 多响应
            'reasoning_effort', # 推理努力
            'service_tier',    # 服务层级
            'verbosity'        # 详细程度
        ]
        
        for param_name in check_order:
            start_time = time.time()
            if verbose:
                logger.info(f"Checking {param_name}...")
                logger.info("-" * 40)
            
            try:
                # 特殊处理需要额外参数的检查器
                if param_name == 'temperature':
                    results[param_name] = self.manager.check_parameter(model, param_name, temperature=0.8)
                elif param_name == 'top_p':
                    results[param_name] = self.manager.check_parameter(model, param_name, top_p=0.1)
                elif param_name == 'token_limit':
                    results[param_name] = self.manager.check_parameter(model, param_name, max_tokens=50)
                elif param_name == 'logprobs':
                    results[param_name] = self.manager.check_parameter(model, param_name, logprobs=True, top_logprobs=2)
                elif param_name == 'reasoning_effort':
                    results[param_name] = self.manager.check_parameter(model, param_name, reasoning_effort='medium')
                elif param_name == 'multi_response':
                    results[param_name] = self.manager.check_parameter(model, param_name, n=3)
                elif param_name == 'verbosity':
                    results[param_name] = self.manager.check_parameter(model, param_name, verbosity='medium')
                else:
                    results[param_name] = self.manager.check_parameter(model, param_name)
                
                elapsed = time.time() - start_time
                status = "PASS" if results[param_name] else "FAIL"
                if verbose:
                    logger.info(f"Completed in {elapsed:.2f}s - {status}")
                    
            except Exception as e:
                elapsed = time.time() - start_time
                results[param_name] = False
                if verbose:
                    logger.error(f"Error after {elapsed:.2f}s: {str(e)}")
        
        total_elapsed = time.time() - total_start_time
        
        # 输出汇总报告
        self._generate_summary_report(results, total_elapsed, verbose)
        
        return results
    
    def run_parallel_checks(self, model: str, max_workers: int = 3) -> Dict[str, bool]:
        """并行执行参数检查（适用于独立参数）"""
        logger.info(f"Starting parallel parameter checks for model: {model}")
        logger.info("="*60)
        
        # 可以并行检查的参数列表（独立的参数）
        parallel_params = ['temperature', 'top_p', 'logprobs', 'frequency_penalty', 'verbosity']
        
        results = {}
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_param = {}
            
            for param in parallel_params:
                if param == 'temperature':
                    future = executor.submit(self.manager.check_parameter, model, param, temperature=0.8)
                elif param == 'top_p':
                    future = executor.submit(self.manager.check_parameter, model, param, top_p=0.1)
                elif param == 'logprobs':
                    future = executor.submit(self.manager.check_parameter, model, param, logprobs=True, top_logprobs=2)
                elif param == 'verbosity':
                    future = executor.submit(self.manager.check_parameter, model, param, verbosity='medium')
                else:
                    future = executor.submit(self.manager.check_parameter, model, param)
                future_to_param[future] = param
            
            for future in as_completed(future_to_param):
                param = future_to_param[future]
                try:
                    results[param] = future.result()
                    status = "PASS" if results[param] else "FAIL"
                    logger.info(f"{param:20} {status}")
                except Exception as e:
                    results[param] = False
                    logger.error(f"{param:20} ERROR: {str(e)}")
        
        # 顺序检查需要特殊处理的参数
        sequential_params = [p for p in self.manager.checkers.keys() if p not in parallel_params]
        for param in sequential_params:
            try:
                if param == 'token_limit':
                    results[param] = self.manager.check_parameter(model, param, max_tokens=50)
                elif param == 'reasoning_effort':
                    results[param] = self.manager.check_parameter(model, param, reasoning_effort='medium')
                elif param == 'multi_response':
                    results[param] = self.manager.check_parameter(model, param, n=3)
                else:
                    results[param] = self.manager.check_parameter(model, param)
                    
                status = "PASS" if results[param] else "FAIL"
                logger.info(f"{param:20} {status}")
            except Exception as e:
                results[param] = False
                logger.error(f"{param:20} ERROR: {str(e)}")
        
        elapsed = time.time() - start_time
        self._generate_summary_report(results, elapsed, verbose=True)
        
        return results
    
    def _generate_summary_report(self, results: Dict[str, bool], elapsed_time: float, verbose: bool = True):
        """生成汇总报告"""
        if verbose:
            logger.info("="*60)
            logger.info("CHATCOMPLETION PARAMETER CHECK SUMMARY REPORT")
            logger.info("="*60)
            
            # 按状态分组显示
            valid_params = [param for param, is_valid in results.items() if is_valid]
            invalid_params = [param for param, is_valid in results.items() if not is_valid]
            
            if valid_params:
                logger.info(f"VALID PARAMETERS ({len(valid_params)}):")
                for param in sorted(valid_params):
                    logger.info(f"   • {param}")
            
            if invalid_params:
                logger.info(f"INVALID PARAMETERS ({len(invalid_params)}):")
                for param in sorted(invalid_params):
                    logger.info(f"   • {param}")
            
            # 统计信息
            total_count = len(results)
            valid_count = len(valid_params)
            success_rate = (valid_count / total_count * 100) if total_count > 0 else 0
            
            logger.info(f"STATISTICS:")
            logger.info(f"   • Total Parameters: {total_count}")
            logger.info(f"   • Valid: {valid_count}")
            logger.info(f"   • Invalid: {len(invalid_params)}")
            logger.info(f"   • Success Rate: {success_rate:.1f}%")
            logger.info(f"   • Total Time: {elapsed_time:.2f}s")
            
            # 评估结果
            if success_rate >= 80:
                logger.info("EXCELLENT: Model supports most ChatCompletion parameters!")
            elif success_rate >= 60:
                logger.info("GOOD: Model supports majority of ChatCompletion parameters.")
            elif success_rate >= 40:
                logger.info("FAIR: Model supports some ChatCompletion parameters.")
            else:
                logger.info("POOR: Model supports few ChatCompletion parameters.")


# 便捷函数，用于与check_param_chain.py配合使用
def get_chat_completion_checkers():
    """获取所有ChatCompletion参数检查器类"""
    return [
        LogProbsChecker,
        FrequencyPenaltyChecker,
        TokenLimitChecker,
        MultiResponseChecker,
        ReasoningEffortChecker,
        ResponseFormatChecker,
        ServiceTierChecker,
        StreamChecker,
        TemperatureChecker,
        TopPChecker,
        VerbosityChecker
    ]


def run_all_checks(model: str, client: OpenAI):
    """运行所有参数检查（向后兼容的简化版本）"""
    manager = ParameterCheckManager(client)
    runner = ParameterCheckRunner(manager)
    return runner.run_sequential_checks(model, verbose=True)


def create_openai_client() -> OpenAI:
    """创建OpenAI客户端"""
    # 使用统一的客户端管理器获取客户端
    from factories.client_manager import get_default_client
    return get_default_client()


if __name__ == '__main__':
    # 初始化服务和检查器
    client = create_openai_client()
    manager = ParameterCheckManager(client)
    runner = ParameterCheckRunner(manager)
    
    # 设置模型
    model = "gpt-4"
    # model = "gpt-3.5-turbo"
    
    # 选择运行模式
    run_mode = "sequential"  # 可选: "sequential" 或 "parallel"
    
    if run_mode == "sequential":
        # 顺序执行所有检查
        results = runner.run_sequential_checks(model, verbose=True)
    else:
        # 并行执行检查
        results = runner.run_parallel_checks(model, max_workers=3)
    
    # 可选：保存结果到文件
    save_results = True
    if save_results:
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"chatcompletion_parameter_check_results_{model}_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump({
                'model': model,
                'timestamp': timestamp,
                'api_type': 'chatcompletion',
                'results': results,
                'summary': {
                    'total': len(results),
                    'valid': sum(results.values()),
                    'invalid': len(results) - sum(results.values())
                }
            }, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Results saved to: {filename}")