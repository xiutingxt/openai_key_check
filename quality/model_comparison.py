"""
模型质量对比工具
用于检测模型是否存在以次充好的情况
"""

import time
import statistics
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass
from openai import OpenAI

from config.settings import get_settings
from utils.text_similarity import calculate_text_similarity
from exceptions.handlers import get_exception_handler


@dataclass
class QualityTestResult:
    """质量测试结果"""
    model_name: str
    question: str
    response: str
    response_time: float
    token_count: int
    similarity_score: Optional[float] = None
    quality_score: Optional[float] = None
    is_consistent: Optional[bool] = None


@dataclass
class ComparisonResult:
    """对比测试结果"""
    test_model: str
    reference_model: str
    questions: List[str]
    test_results: List[QualityTestResult]
    reference_results: List[QualityTestResult]
    average_similarity: float
    consistency_score: float
    quality_difference: float
    suspicion_level: str  # "low", "medium", "high"


class ModelQualityChecker:
    """模型质量检查器"""
    
    def __init__(self, client: OpenAI):
        self.client = client
        self.settings = get_settings()
        self.exception_handler = get_exception_handler()
        self.logger = __import__('logging').getLogger(__name__)
    
    def compare_with_official(self, 
                            test_model: str, 
                            reference_model: str,
                            questions: Optional[List[str]] = None) -> ComparisonResult:
        """
        与官方模型进行质量对比
        
        Args:
            test_model: 待测试的模型
            reference_model: 参考的官方模型
            questions: 测试问题列表
            
        Returns:
            对比结果
        """
        if questions is None:
            questions = self.settings.test.quality_test_questions
        
        self.logger.info(f"开始对比模型质量: {test_model} vs {reference_model}")
        
        # 测试待验证模型
        test_results = self._test_model_responses(test_model, questions)
        
        # 测试参考模型
        reference_results = self._test_model_responses(reference_model, questions)
        
        # 计算相似度
        similarities = []
        for i, (test_res, ref_res) in enumerate(zip(test_results, reference_results)):
            similarity = calculate_text_similarity(
                [test_res.response, ref_res.response],
                self.client
            )
            test_res.similarity_score = similarity
            ref_res.similarity_score = similarity
            similarities.append(similarity)
        
        # 计算一致性分数
        consistency_score = statistics.mean(similarities) if similarities else 0.0
        
        # 计算质量差异
        test_quality = statistics.mean([r.quality_score or 0 for r in test_results])
        ref_quality = statistics.mean([r.quality_score or 0 for r in reference_results])
        quality_difference = abs(test_quality - ref_quality)
        
        # 判断可疑程度
        suspicion_level = self._determine_suspicion_level(
            consistency_score, quality_difference
        )
        
        result = ComparisonResult(
            test_model=test_model,
            reference_model=reference_model,
            questions=questions,
            test_results=test_results,
            reference_results=reference_results,
            average_similarity=consistency_score,
            consistency_score=consistency_score,
            quality_difference=quality_difference,
            suspicion_level=suspicion_level
        )
        
        self.logger.info(f"质量对比完成，可疑程度: {suspicion_level}")
        return result
    
    def detect_model_substitution(self, 
                                 claimed_model: str,
                                 test_questions: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        检测模型替换（用低级模型冒充高级模型）
        
        Args:
            claimed_model: 声称的模型名称
            test_questions: 测试问题列表
            
        Returns:
            检测结果
        """
        if test_questions is None:
            test_questions = self.settings.test.quality_test_questions[:3]  # 使用前3个问题
        
        self.logger.info(f"检测模型替换: {claimed_model}")
        
        # 获取模型响应
        results = self._test_model_responses(claimed_model, test_questions)
        
        # 分析响应特征
        analysis = self._analyze_response_characteristics(results)
        
        # 判断是否可能被替换
        substitution_indicators = {
            "response_length_analysis": analysis["length_analysis"],
            "response_quality_analysis": analysis["quality_analysis"],
            "response_time_analysis": analysis["time_analysis"],
            "consistency_analysis": analysis["consistency_analysis"],
        }
        
        # 计算替换概率
        substitution_probability = self._calculate_substitution_probability(
            claimed_model, substitution_indicators
        )
        
        return {
            "model_name": claimed_model,
            "test_results": results,
            "substitution_indicators": substitution_indicators,
            "substitution_probability": substitution_probability,
            "is_suspicious": substitution_probability > 0.5,
            "recommendation": self._get_substitution_recommendation(substitution_probability)
        }
    
    def test_context_length(self, model: str, target_tokens: int = 8000) -> Dict[str, Any]:
        """
        测试模型上下文长度支持
        
        Args:
            model: 模型名称
            target_tokens: 目标token数量
            
        Returns:
            测试结果
        """
        self.logger.info(f"测试模型上下文长度: {model}, 目标: {target_tokens} tokens")
        
        # 生成长文本
        long_text = self._generate_long_text(target_tokens)
        
        try:
            start_time = time.time()
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "你是一个AI助手。"},
                    {"role": "user", "content": f"请总结以下文本的主要内容：\n\n{long_text[:10000]}..."}  # 限制文本长度避免token超限
                ],
                max_tokens=500,
                temperature=0.1
            )
            response_time = time.time() - start_time
            
            # 获取使用统计
            usage = response.usage
            input_tokens = usage.prompt_tokens if usage else 0
            output_tokens = usage.completion_tokens if usage else 0
            total_tokens = usage.total_tokens if usage else 0
            
            # 判断是否支持目标长度
            supports_target_length = input_tokens >= target_tokens * 0.8  # 允许20%误差
            
            result = {
                "model": model,
                "target_tokens": target_tokens,
                "actual_input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": total_tokens,
                "response_time": response_time,
                "supports_target_length": supports_target_length,
                "response_text": response.choices[0].message.content,
                "success": True
            }
            
            self.logger.info(f"上下文长度测试完成，支持目标长度: {supports_target_length}")
            return result
            
        except Exception as e:
            error_info = self.exception_handler.handle_exception(e, {
                "model": model,
                "target_tokens": target_tokens,
                "operation": "context_length_test"
            })
            
            return {
                "model": model,
                "target_tokens": target_tokens,
                "error": str(e),
                "error_type": error_info.error_type.value,
                "success": False
            }
    
    def _test_model_responses(self, model: str, questions: List[str]) -> List[QualityTestResult]:
        """测试模型对一系列问题的响应"""
        results = []
        
        for question in questions:
            try:
                start_time = time.time()
                response = self.client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": "你是一个专业的AI助手，请提供准确、详细的回答。"},
                        {"role": "user", "content": question}
                    ],
                    max_tokens=1000,
                    temperature=0.7
                )
                response_time = time.time() - start_time
                
                # 提取响应信息
                response_text = response.choices[0].message.content
                usage = response.usage
                
                result = QualityTestResult(
                    model_name=model,
                    question=question,
                    response=response_text,
                    response_time=response_time,
                    token_count=usage.total_tokens if usage else 0,
                    quality_score=self._calculate_quality_score(response_text)
                )
                
                results.append(result)
                
            except Exception as e:
                self.logger.error(f"测试模型 {model} 时出错: {e}")
                # 创建失败的结果
                result = QualityTestResult(
                    model_name=model,
                    question=question,
                    response="",
                    response_time=0.0,
                    token_count=0,
                    quality_score=0.0
                )
                results.append(result)
        
        return results
    
    def _calculate_quality_score(self, response: str) -> float:
        """计算响应质量分数"""
        if not response or not response.strip():
            return 0.0
        
        score = 0.0
        
        # 长度评分 (0-0.3)
        length = len(response)
        if length >= 100:
            score += 0.3
        elif length >= 50:
            score += 0.2
        elif length >= 20:
            score += 0.1
        
        # 结构评分 (0-0.3)
        if any(marker in response for marker in ['。', '！', '？', '.', '!', '?']):
            score += 0.1
        if any(marker in response for marker in ['\n', '，', ',', '；', ';']):
            score += 0.1
        if len(response.split()) > 10:  # 超过10个词
            score += 0.1
        
        # 内容丰富度评分 (0-0.4)
        unique_chars = len(set(response))
        if unique_chars > 20:
            score += 0.2
        elif unique_chars > 10:
            score += 0.1
        
        # 检查是否包含具体信息
        if any(word in response for word in ['因为', '所以', '首先', '其次', '最后', '例如', '比如']):
            score += 0.1
        
        if any(word in response for word in ['数据', '研究', '分析', '方法', '技术', '系统']):
            score += 0.1
        
        return min(score, 1.0)
    
    def _analyze_response_characteristics(self, results: List[QualityTestResult]) -> Dict[str, Any]:
        """分析响应特征"""
        if not results:
            return {}
        
        response_lengths = [len(r.response) for r in results]
        response_times = [r.response_time for r in results]
        quality_scores = [r.quality_score or 0 for r in results]
        
        return {
            "length_analysis": {
                "average": statistics.mean(response_lengths),
                "min": min(response_lengths),
                "max": max(response_lengths),
                "std": statistics.stdev(response_lengths) if len(response_lengths) > 1 else 0
            },
            "time_analysis": {
                "average": statistics.mean(response_times),
                "min": min(response_times),
                "max": max(response_times),
                "std": statistics.stdev(response_times) if len(response_times) > 1 else 0
            },
            "quality_analysis": {
                "average": statistics.mean(quality_scores),
                "min": min(quality_scores),
                "max": max(quality_scores),
                "std": statistics.stdev(quality_scores) if len(quality_scores) > 1 else 0
            },
            "consistency_analysis": {
                "response_count": len(results),
                "quality_variance": statistics.variance(quality_scores) if len(quality_scores) > 1 else 0
            }
        }
    
    def _calculate_substitution_probability(self, 
                                          claimed_model: str,
                                          indicators: Dict[str, Any]) -> float:
        """计算模型替换概率"""
        probability = 0.0
        
        # 基于响应长度分析
        length_avg = indicators["response_length_analysis"]["average"]
        if claimed_model.lower() in ["gpt-4", "gpt-4o"] and length_avg < 100:
            probability += 0.3
        elif claimed_model.lower() in ["gpt-3.5-turbo", "gpt-4o-mini"] and length_avg > 500:
            probability += 0.2
        
        # 基于响应时间分析
        time_avg = indicators["response_time_analysis"]["average"]
        if claimed_model.lower() in ["gpt-4", "gpt-4o"] and time_avg > 10:
            probability += 0.2
        elif claimed_model.lower() in ["gpt-3.5-turbo", "gpt-4o-mini"] and time_avg < 2:
            probability += 0.1
        
        # 基于质量分析
        quality_avg = indicators["quality_analysis"]["average"]
        if claimed_model.lower() in ["gpt-4", "gpt-4o"] and quality_avg < 0.5:
            probability += 0.3
        elif claimed_model.lower() in ["gpt-3.5-turbo", "gpt-4o-mini"] and quality_avg > 0.8:
            probability += 0.2
        
        return min(probability, 1.0)
    
    def _determine_suspicion_level(self, consistency_score: float, quality_difference: float) -> str:
        """确定可疑程度"""
        if consistency_score > 0.8 and quality_difference < 0.2:
            return "low"
        elif consistency_score > 0.6 and quality_difference < 0.4:
            return "medium"
        else:
            return "high"
    
    def _get_substitution_recommendation(self, probability: float) -> str:
        """获取替换检测建议"""
        if probability < 0.3:
            return "模型表现正常，无明显替换迹象"
        elif probability < 0.7:
            return "模型表现存在异常，建议进一步测试"
        else:
            return "模型很可能被替换，建议联系供应商确认"
    
    def _generate_long_text(self, target_tokens: int) -> str:
        """生成长文本用于上下文测试"""
        # 生成重复的段落来达到目标长度
        paragraph = """
        人工智能（Artificial Intelligence，AI）是计算机科学的一个分支，它企图了解智能的实质，并生产出一种新的能以人类智能相似的方式做出反应的智能机器。该领域的研究包括机器人、语言识别、图像识别、自然语言处理和专家系统等。

        机器学习是人工智能的一个重要分支，它是一种通过算法使机器能够从数据中学习并做出决策或预测的方法。深度学习是机器学习的一个子集，它使用多层神经网络来模拟人脑的工作方式。

        自然语言处理（NLP）是人工智能和语言学领域的分支学科。此领域探讨如何处理及运用自然语言；自然语言处理包括多个方面和步骤，基本有认知、理解、生成等部分。
        """
        
        # 估算每个段落的token数量（粗略估计：1个中文字符约等于1.5个token）
        paragraph_tokens = len(paragraph) * 1.5
        repetitions = max(1, int(target_tokens / paragraph_tokens))
        
        return "\n\n".join([paragraph] * repetitions)


if __name__ == "__main__":
    # 测试模型质量检查器
    from factories.client_factory import create_default_client
    
    client = create_default_client()
    if client:
        checker = ModelQualityChecker(client)
        
        # 测试模型替换检测
        result = checker.detect_model_substitution("gpt-4o")
        print(f"模型替换检测结果: {result}")
        
        # 测试上下文长度
        context_result = checker.test_context_length("gpt-4o", 4000)
        print(f"上下文长度测试结果: {context_result}")
    else:
        print("无法创建客户端")