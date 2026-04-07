"""
标准评测集测试工具
支持MMLU、C-Eval等标准评测集
"""

import json
import time
import statistics
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
from openai import OpenAI

from config.settings import get_settings
from exceptions.handlers import get_exception_handler


@dataclass
class QuestionItem:
    """评测题目项"""
    question: str
    options: List[str]
    correct_answer: str
    category: str
    difficulty: str = "medium"


@dataclass
class EvaluationResult:
    """评测结果"""
    model: str
    dataset: str
    total_questions: int
    correct_answers: int
    accuracy: float
    category_scores: Dict[str, float]
    difficulty_scores: Dict[str, float]
    response_time: float
    detailed_results: List[Dict[str, Any]]


class StandardEvaluator:
    """标准评测集评估器"""
    
    def __init__(self, client: OpenAI):
        self.client = client
        self.settings = get_settings()
        self.exception_handler = get_exception_handler()
        self.logger = __import__('logging').getLogger(__name__)
    
    def run_mmlu_evaluation(self, 
                           model: str,
                           categories: Optional[List[str]] = None,
                           max_questions_per_category: int = 10) -> EvaluationResult:
        """
        运行MMLU评测
        
        Args:
            model: 模型名称
            categories: 要评测的类别列表
            max_questions_per_category: 每个类别的最大题目数
            
        Returns:
            MMLU评测结果
        """
        if categories is None:
            categories = ["high_school_mathematics", "high_school_physics", "computer_science", "history"]
        
        self.logger.info(f"开始MMLU评测: {model}, 类别: {categories}")
        
        # 生成或加载MMLU题目
        questions = self._generate_mmlu_questions(categories, max_questions_per_category)
        
        # 执行评测
        return self._run_evaluation(model, questions, "MMLU")
    
    def run_ceval_evaluation(self, 
                           model: str,
                           categories: Optional[List[str]] = None,
                           max_questions_per_category: int = 10) -> EvaluationResult:
        """
        运行C-Eval评测
        
        Args:
            model: 模型名称
            categories: 要评测的类别列表
            max_questions_per_category: 每个类别的最大题目数
            
        Returns:
            C-Eval评测结果
        """
        if categories is None:
            categories = ["高中数学", "高中物理", "计算机科学", "历史"]
        
        self.logger.info(f"开始C-Eval评测: {model}, 类别: {categories}")
        
        # 生成或加载C-Eval题目
        questions = self._generate_ceval_questions(categories, max_questions_per_category)
        
        # 执行评测
        return self._run_evaluation(model, questions, "C-Eval")
    
    def run_custom_evaluation(self,
                             model: str,
                             questions: List[QuestionItem],
                             dataset_name: str = "Custom") -> EvaluationResult:
        """
        运行自定义评测
        
        Args:
            model: 模型名称
            questions: 题目列表
            dataset_name: 数据集名称
            
        Returns:
            自定义评测结果
        """
        self.logger.info(f"开始自定义评测: {model}, 题目数: {len(questions)}")
        return self._run_evaluation(model, questions, dataset_name)
    
    def compare_models_on_dataset(self,
                                 models: List[str],
                                 dataset: str = "MMLU",
                                 categories: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        在指定数据集上对比多个模型
        
        Args:
            models: 要对比的模型列表
            dataset: 数据集名称
            categories: 评测类别
            
        Returns:
            模型对比结果
        """
        self.logger.info(f"开始模型对比评测: {models}, 数据集: {dataset}")
        
        results = {}
        
        for model in models:
            try:
                if dataset == "MMLU":
                    result = self.run_mmlu_evaluation(model, categories)
                elif dataset == "C-Eval":
                    result = self.run_ceval_evaluation(model, categories)
                else:
                    self.logger.error(f"不支持的数据集: {dataset}")
                    continue
                
                results[model] = result
                
            except Exception as e:
                self.logger.error(f"模型 {model} 评测失败: {e}")
                continue
        
        # 生成对比报告
        comparison = self._generate_comparison_report(results, dataset)
        
        self.logger.info(f"模型对比评测完成: {len(results)} 个模型")
        return comparison
    
    def _run_evaluation(self, model: str, questions: List[QuestionItem], dataset_name: str) -> EvaluationResult:
        """执行评测"""
        start_time = time.time()
        detailed_results = []
        category_scores = {}
        difficulty_scores = {}
        
        correct_count = 0
        
        for i, question_item in enumerate(questions):
            try:
                # 构建提示词
                prompt = self._build_evaluation_prompt(question_item)
                
                # 获取模型回答
                response = self.client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": "你是一个专业的答题助手，请仔细分析题目并选择正确答案。"},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=200,
                    temperature=0.1
                )
                
                model_answer = self._extract_answer_from_response(response.choices[0].message.content)
                is_correct = model_answer.upper() == question_item.correct_answer.upper()
                
                if is_correct:
                    correct_count += 1
                
                # 记录详细结果
                detailed_result = {
                    "question_index": i,
                    "question": question_item.question,
                    "options": question_item.options,
                    "correct_answer": question_item.correct_answer,
                    "model_answer": model_answer,
                    "is_correct": is_correct,
                    "category": question_item.category,
                    "difficulty": question_item.difficulty,
                    "model_response": response.choices[0].message.content
                }
                detailed_results.append(detailed_result)
                
                # 更新类别和难度统计
                category = question_item.category
                difficulty = question_item.difficulty
                
                if category not in category_scores:
                    category_scores[category] = {"correct": 0, "total": 0}
                category_scores[category]["total"] += 1
                if is_correct:
                    category_scores[category]["correct"] += 1
                
                if difficulty not in difficulty_scores:
                    difficulty_scores[difficulty] = {"correct": 0, "total": 0}
                difficulty_scores[difficulty]["total"] += 1
                if is_correct:
                    difficulty_scores[difficulty]["correct"] += 1
                
                self.logger.debug(f"题目 {i+1}/{len(questions)} 完成，正确: {is_correct}")
                
            except Exception as e:
                error_info = self.exception_handler.handle_exception(e, {
                    "model": model,
                    "question_index": i,
                    "category": question_item.category,
                    "dataset": dataset_name
                })
                
                # 记录错误结果
                detailed_result = {
                    "question_index": i,
                    "question": question_item.question,
                    "options": question_item.options,
                    "correct_answer": question_item.correct_answer,
                    "model_answer": "ERROR",
                    "is_correct": False,
                    "category": question_item.category,
                    "difficulty": question_item.difficulty,
                    "error": str(e)
                }
                detailed_results.append(detailed_result)
        
        # 计算最终分数
        total_time = time.time() - start_time
        accuracy = correct_count / len(questions) if questions else 0.0
        
        # 转换类别和难度分数为百分比
        category_final_scores = {
            cat: scores["correct"] / scores["total"] 
            for cat, scores in category_scores.items()
        }
        difficulty_final_scores = {
            diff: scores["correct"] / scores["total"] 
            for diff, scores in difficulty_scores.items()
        }
        
        result = EvaluationResult(
            model=model,
            dataset=dataset_name,
            total_questions=len(questions),
            correct_answers=correct_count,
            accuracy=accuracy,
            category_scores=category_final_scores,
            difficulty_scores=difficulty_final_scores,
            response_time=total_time,
            detailed_results=detailed_results
        )
        
        self.logger.info(f"评测完成: {model}, 准确率: {accuracy:.2%}")
        return result
    
    def _build_evaluation_prompt(self, question_item: QuestionItem) -> str:
        """构建评测提示词"""
        prompt = f"""请回答以下选择题，只回答选项字母（A、B、C、D），不需要解释。

题目：{question_item.question}

选项：
"""
        for i, option in enumerate(question_item.options):
            prompt += f"{chr(65 + i)}. {option}\n"
        
        prompt += "\n你的答案："
        return prompt
    
    def _extract_answer_from_response(self, response: str) -> str:
        """从模型响应中提取答案"""
        response = response.strip().upper()
        
        # 寻找选项字母
        for letter in ['A', 'B', 'C', 'D']:
            if letter in response:
                return letter
        
        # 如果没有找到字母，尝试从开头提取
        if response and response[0] in ['A', 'B', 'C', 'D']:
            return response[0]
        
        return "UNKNOWN"
    
    def _generate_mmlu_questions(self, categories: List[str], max_per_category: int) -> List[QuestionItem]:
        """生成MMLU题目"""
        # 这里是简化的题目生成，实际应用中应该从标准数据集加载
        questions = []
        
        # 示例题目
        sample_questions = {
            "high_school_mathematics": [
                QuestionItem(
                    question="如果 f(x) = 2x + 3，那么 f(5) 等于多少？",
                    options=["8", "10", "13", "15"],
                    correct_answer="C",
                    category="high_school_mathematics",
                    difficulty="easy"
                ),
                QuestionItem(
                    question="方程 x² - 5x + 6 = 0 的解是什么？",
                    options=["x = 2, 3", "x = 1, 6", "x = -2, -3", "x = 0, 5"],
                    correct_answer="A",
                    category="high_school_mathematics",
                    difficulty="medium"
                )
            ],
            "high_school_physics": [
                QuestionItem(
                    question="光在真空中的速度约为？",
                    options=["3×10⁸ m/s", "3×10⁶ m/s", "3×10¹⁰ m/s", "3×10⁴ m/s"],
                    correct_answer="A",
                    category="high_school_physics",
                    difficulty="easy"
                ),
                QuestionItem(
                    question="牛顿第二定律的数学表达式是？",
                    options=["F = ma", "F = mv", "F = mg", "F = mv²"],
                    correct_answer="A",
                    category="high_school_physics",
                    difficulty="medium"
                )
            ],
            "computer_science": [
                QuestionItem(
                    question="二进制数 1010 转换为十进制是？",
                    options=["8", "10", "12", "14"],
                    correct_answer="B",
                    category="computer_science",
                    difficulty="easy"
                ),
                QuestionItem(
                    question="以下哪个不是面向对象编程的特性？",
                    options=["封装", "继承", "多态", "递归"],
                    correct_answer="D",
                    category="computer_science",
                    difficulty="medium"
                )
            ],
            "history": [
                QuestionItem(
                    question="第二次世界大战结束于哪一年？",
                    options=["1943", "1944", "1945", "1946"],
                    correct_answer="C",
                    category="history",
                    difficulty="easy"
                ),
                QuestionItem(
                    question="文艺复兴起源于哪个国家？",
                    options=["法国", "德国", "意大利", "英国"],
                    correct_answer="C",
                    category="history",
                    difficulty="medium"
                )
            ]
        }
        
        for category in categories:
            if category in sample_questions:
                category_questions = sample_questions[category][:max_per_category]
                questions.extend(category_questions)
        
        return questions
    
    def _generate_ceval_questions(self, categories: List[str], max_per_category: int) -> List[QuestionItem]:
        """生成C-Eval题目"""
        # 类似MMLU，但使用中文题目
        questions = []
        
        sample_questions = {
            "高中数学": [
                QuestionItem(
                    question="如果函数 f(x) = x² + 2x - 3，那么 f(2) 的值是？",
                    options=["3", "5", "7", "9"],
                    correct_answer="B",
                    category="高中数学",
                    difficulty="easy"
                )
            ],
            "高中物理": [
                QuestionItem(
                    question="标准大气压的数值约为？",
                    options=["101.3 kPa", "1013 kPa", "10.13 kPa", "1.013 kPa"],
                    correct_answer="A",
                    category="高中物理",
                    difficulty="easy"
                )
            ],
            "计算机科学": [
                QuestionItem(
                    question="以下哪个是合法的Python变量名？",
                    options=["2var", "var-name", "var_name", "var.name"],
                    correct_answer="C",
                    category="计算机科学",
                    difficulty="easy"
                )
            ],
            "历史": [
                QuestionItem(
                    question="中华人民共和国成立于哪一年？",
                    options=["1947", "1948", "1949", "1950"],
                    correct_answer="C",
                    category="历史",
                    difficulty="easy"
                )
            ]
        }
        
        for category in categories:
            if category in sample_questions:
                category_questions = sample_questions[category][:max_per_category]
                questions.extend(category_questions)
        
        return questions
    
    def _generate_comparison_report(self, results: Dict[str, EvaluationResult], dataset: str) -> Dict[str, Any]:
        """生成对比报告"""
        comparison = {
            "dataset": dataset,
            "models": list(results.keys()),
            "test_time": time.time(),
            "individual_results": {},
            "ranking": [],
            "summary": {}
        }
        
        # 收集各模型数据
        model_data = {}
        for model, result in results.items():
            model_data[model] = {
                "accuracy": result.accuracy,
                "total_questions": result.total_questions,
                "correct_answers": result.correct_answers,
                "response_time": result.response_time,
                "category_scores": result.category_scores,
                "difficulty_scores": result.difficulty_scores
            }
            
            comparison["individual_results"][model] = {
                "accuracy": result.accuracy,
                "correct_answers": result.correct_answers,
                "total_questions": result.total_questions,
                "response_time": result.response_time
            }
        
        # 性能排名
        ranked_models = sorted(
            [(model, data["accuracy"]) for model, data in model_data.items()],
            key=lambda x: x[1],
            reverse=True
        )
        
        comparison["ranking"] = [
            {"model": model, "accuracy": accuracy, "rank": i + 1}
            for i, (model, accuracy) in enumerate(ranked_models)
        ]
        
        # 汇总统计
        all_accuracies = [data["accuracy"] for data in model_data.values()]
        all_response_times = [data["response_time"] for data in model_data.values()]
        
        comparison["summary"] = {
            "best_model": ranked_models[0][0] if ranked_models else None,
            "average_accuracy": statistics.mean(all_accuracies) if all_accuracies else 0.0,
            "accuracy_std": statistics.stdev(all_accuracies) if len(all_accuracies) > 1 else 0.0,
            "average_response_time": statistics.mean(all_response_times) if all_response_times else 0.0,
            "total_models_tested": len(results)
        }
        
        return comparison


if __name__ == "__main__":
    # 测试标准评测器
    from factories.client_factory import create_default_client
    
    client = create_default_client()
    if client:
        evaluator = StandardEvaluator(client)
        
        # 运行MMLU评测
        mmlu_result = evaluator.run_mmlu_evaluation("gpt-4o", max_questions_per_category=2)
        print(f"MMLU评测结果: {mmlu_result.accuracy:.2%}")
        
        # 模型对比
        models = ["gpt-4o", "gpt-3.5-turbo"]
        comparison = evaluator.compare_models_on_dataset(models, "MMLU")
        print(f"模型对比完成: {comparison['summary']['best_model']} 最佳")
    else:
        print("无法创建客户端")