"""
模型检查器专用日志记录模块
提供模型检查相关的专用日志方法
"""
from typing import List, Dict

from models import ModelCheckStatus
from utils.logging_config import get_logger


class ModelCheckLogger:
    """模型检查器专用日志记录器"""
    
    def __init__(self, name: str = "model_checker"):
        # 使用统一的日志配置
        self.logger = get_logger(name)
    
    def log_check_start(self, model_count: int):
        """记录检查开始"""
        self.logger.info(f"开始检查 {model_count} 个模型")
    
    def log_check_result(self, result):
        """记录单个检查结果"""
        if result.is_valid:
            self.logger.info(f"✓ 模型 {result.model} 通过 {result.check_type} 检查")
        else:
            self.logger.warning(f"✗ 模型 {result.model} {result.check_type} 检查失败: {result.error}")
    
    def log_summary(self, results: Dict[str, List]):
        """记录检查总结"""
        total_models = set()
        passed_models = set()
        failed_models = set()
        
        for check_type, check_results in results.items():
            for result in check_results:
                total_models.add(result.model)
                if result.status == ModelCheckStatus.SUCCESS:
                    passed_models.add(result.model)
                else:
                    failed_models.add(result.model)
        
        self.logger.info("=" * 50)
        self.logger.info("检查总结:")
        self.logger.info(f"总模型数: {len(total_models)}")
        self.logger.info(f"通过检查: {len(passed_models)}")
        self.logger.info(f"检查失败: {len(failed_models)}")
        
        if passed_models:
            self.logger.info(f"有效模型: {', '.join(sorted(passed_models))}")
        
        if failed_models:
            self.logger.warning(f"无效模型: {', '.join(sorted(failed_models))}")
        
        self.logger.info("=" * 50)
    
    def log_check_type_summary(self, results: Dict[str, List]):
        """按检查类型记录统计"""
        self.logger.info("各检查类型统计:")
        for check_type, check_results in results.items():
            passed = sum(1 for r in check_results if r.status == ModelCheckStatus.SUCCESS)
            failed = sum(1 for r in check_results if r.status == ModelCheckStatus.FAILED)
            self.logger.info(f"  {check_type}: 通过 {passed}, 失败 {failed}")


# 全局日志记录器实例
default_logger = ModelCheckLogger()