import math
import os
import random
import re
from typing import List, Dict, Optional, Any
from collections import defaultdict
import concurrent.futures

import pandas as pd
from tqdm import tqdm

from openai import OpenAI

from config.const import PROJECT_DIR
from config.model_prices import get_model_price
from config.dataset_configs import get_dataset_info
from utils.dataset_utils import load_local_dataset
from utils.token_utils import count_chat_prompt_tokens

# ============================================================
# OpenAI Client —— 全局单例
# ============================================================

OPENAI_API_KEY = "your-api-key"
BASE_URL = "https://aiproxy.lmzgc.cn:8080/v1"

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY", OPENAI_API_KEY),
                base_url=os.getenv("OPENAI_API_BASE_URL", BASE_URL))

# ============================================================
# Token 与费用估算
# ============================================================

def estimate_total_tokens(prompt: str,
                          model: str,
                          max_response_tokens: int) -> int:
    messages = [{"role": "user", "content": prompt}]
    prompt_tokens = count_chat_prompt_tokens(messages, model)
    return prompt_tokens + max_response_tokens


def compute_real_cost(results, price_per_1k_tokens):
    total_tokens = sum(r["total_tokens"] for r in results.values())
    return (total_tokens / 1000.0) * price_per_1k_tokens
# ============================================================
# Prompt 模板
# ============================================================

def build_prompt(row: dict) -> str:
    q = row["question"]
    choices = row["options"] if "options" in row else row["choices"]

    option_lines = []
    for i, op in enumerate(choices):
        option_lines.append(f"{chr(ord('A') + i)}. {op}")

    return f"""You are an expert. Answer the following multiple-choice question with only the letter.

Question:
{q}

Options:
{chr(ord('A'))}. {choices[0]}
{chr(ord('A')+1)}. {choices[1]}
{chr(ord('A')+2)}. {choices[2]}
{chr(ord('A')+3)}. {choices[3]}

Answer with only a single letter (A, B, C, or D).
"""

# ============================================================
# 在预算限制下分层抽样
# ============================================================

def stratified_sample(df,
                      budget_usd,
                      price_per_1k_tokens,
                      model,
                      max_response_tokens=4,
                      stratify_by=None):
    if stratify_by is None:
        stratify_by = ["subject"] if "subject" in df.columns else []

    # 分层
    buckets = defaultdict(list)
    for idx, row in df.iterrows():
        key = tuple(row[c] for c in stratify_by) if stratify_by else ("ALL",)
        buckets[key].append(idx)

    # 估算每题成本
    cost_table = {}
    for idx in range(len(df)):
        prompt = build_prompt(df.loc[idx])
        total_tokens = estimate_total_tokens(
            prompt=prompt,
            model=model,
            max_response_tokens=max_response_tokens
        )
        cost_table[idx] = (total_tokens / 1000.0) * price_per_1k_tokens

    # 抽样
    selected = []
    budget = budget_usd

    for key, indices in buckets.items():
        random.shuffle(indices)
        for i in indices:
            c = cost_table[i]
            if budget >= c:
                selected.append(i)
                budget -= c
            else:
                break

    return selected, budget, cost_table

# ============================================================
# OpenAI GPT 系列调用函数（批量）
# ============================================================

def openai_inference_fn(prompts: List[str], model="gpt-4.1-mini") -> List[Dict]:
    results = []
    for p in prompts:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": p}],
            max_tokens=32,
            temperature=0.0
        )
        choice = resp.choices[0].message.content
        usage = resp.usage

        results.append({
            "answer_text": choice,
            "prompt_tokens": usage.prompt_tokens,
            "completion_tokens": usage.completion_tokens,
            "total_tokens": usage.total_tokens
        })
    return results

# ============================================================
# 执行推理（并发）
# ============================================================

def run_inference(selected_indices,
                  df,
                  batch_size,
                  model="gpt-4.1-mini",
                  max_workers=4):

    def task(batch):
        prompts = [build_prompt(df.loc[i]) for i in batch]
        return dict(zip(batch, openai_inference_fn(prompts, model=model)))

    results = {}
    batches = [selected_indices[i:i+batch_size] for i in range(0, len(selected_indices), batch_size)]

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = [ex.submit(task, b) for b in batches]
        for fut in tqdm(concurrent.futures.as_completed(futures), total=len(futures)):
            results.update(fut.result())
    return results

# ============================================================
# 解析模型输出 A/B/C/D
# ============================================================
CHOICE_PATTERN = re.compile(
    r"""
    (?:^|\b|[\s:：])      # 开头 / 单词边界 / 分隔符
    ([ABCD])              # 捕获 A/B/C/D
    (?:\b|[\s\.\,\!\?]|$) # 结束边界
    """,
    re.IGNORECASE | re.VERBOSE
)

def parse_choice(output: str) -> str:
    if not output or not isinstance(output, str):
        return ""

    text = output.strip().upper()

    # 1. 直接匹配裸答案（最常见）
    if text in {"A", "B", "C", "D"}:
        return text

    # 2. 正则查找第一个合法选项
    matches = CHOICE_PATTERN.findall(text)
    if len(matches) == 1:
        return matches[0]

    # 3. Markdown 加粗 / 代码块兜底
    md_match = re.findall(r"\*\*([ABCD])\*\*|`([ABCD])`", text)
    if len(md_match) == 1:
        return next(c for c in md_match[0] if c)

    # 4. 中文常见格式兜底（选项C / 答案是C）
    zh_match = re.findall(r"[选项答案是为]*\s*([ABCD])", text)
    if len(zh_match) == 1:
        return zh_match[0]

    # 不可确定 → 判错
    return ""


# ============================================================
# 计算 Accuracy
# ============================================================

def compute_accuracy(results, df):
    correct = 0
    total = 0

    per_subject = defaultdict(lambda: {"ok": 0, "tot": 0})

    for idx, res in results.items():
        row = df.loc[idx]
        pred = parse_choice(res["answer_text"])
        true = row["answer"]

        ok = (pred == true)
        correct += int(ok)
        total += 1

        subj = row.get("subject", "ALL")
        per_subject[subj]["tot"] += 1
        per_subject[subj]["ok"] += int(ok)

    acc = correct / total
    per_subject_acc = {k: v["ok"] / v["tot"] for k, v in per_subject.items()}
    return acc, per_subject_acc

# ============================================================
# 主流程
# ============================================================

def run_eval(
    dataset="mmlu",
    split="test",
    model="gpt-4.1-mini",
    budget_usd=5.0,
    price_per_1k_tokens=0.03,
    batch_size=8,
    dataset_path: Optional[str] = None,
):
    print(f"Loading dataset: {dataset}")
    if not dataset_path:
        if dataset == "mmlu":
            dataset_path = os.path.join(PROJECT_DIR, "assets/datasets/mmlu_test.jsonl")
        elif dataset == "ceval":
            dataset_path = os.path.join(PROJECT_DIR, "assets/datasets/ceval_test.jsonl")
        else:
            raise ValueError(f"Unsupported dataset: {dataset}")

    print(f"Loading local dataset from: {dataset_path}")
    df = load_local_dataset(dataset_path)

    # 抽样
    print("Sampling under budget...")
    selected, remaining, cost_tab = stratified_sample(
        df, budget_usd, price_per_1k_tokens, model
    )
    print(f"Selected {len(selected)} samples, remaining budget = {remaining:.4f}$")

    # 推理
    print("Running inference ...")
    results = run_inference(selected, df, batch_size, model=model)

    # 评价
    print("Computing accuracy ...")
    acc, per_subject = compute_accuracy(results, df)

    print("\n======== FINAL REPORT ========")
    print(f"Model: {model}")
    print(f"Total samples: {len(selected)}")
    print(f"Accuracy: {acc:.4f}")
    print("Per subject:")
    for s, a in per_subject.items():
        print(f"  {s}: {a:.4f}")

    real_cost = compute_real_cost(results, price_per_1k_tokens)
    print(f"Real total tokens: {sum(r['total_tokens'] for r in results.values())}")
    print(f"Real cost (USD): {real_cost:.4f}")

    return {
        "accuracy": acc,
        "per_subject": per_subject,
        "n": len(selected),
        "results": results,
    }


# ============================================================
# 扩展评测集支持
# ============================================================

def load_dataset_with_fallback(dataset_name: str, dataset_path: Optional[str] = None) -> pd.DataFrame:
    """加载数据集，支持自动回退到默认路径"""
    dataset_info = get_dataset_info(dataset_name)
    
    if dataset_path:
        # 使用用户指定的路径
        if not os.path.exists(dataset_path):
            raise FileNotFoundError(f"Dataset path not found: {dataset_path}")
    else:
        # 使用默认路径
        dataset_path = dataset_info["default_path"]
        if not os.path.exists(dataset_path):
            raise FileNotFoundError(f"Default dataset path not found: {dataset_path}")
    
    print(f"Loading dataset: {dataset_info['name']}")
    print(f"Description: {dataset_info['description']}")
    print(f"Dataset path: {dataset_path}")
    
    return load_local_dataset(dataset_path)

def run_eval_enhanced(
    dataset: str = "mmlu",
    model: str = "gpt-4.1-mini",
    budget_usd: float = 5.0,
    price_per_1k_tokens: Optional[float] = None,
    batch_size: int = 8,
    dataset_path: Optional[str] = None,
    stratify_by: Optional[List[str]] = None,
    max_workers: int = 4
) -> Dict[str, Any]:
    """
    增强版评测函数，支持更多评测集
    
    Args:
        dataset: 评测集名称 (mmlu, ceval, gsm8k, arc, hellaswag)
        model: 模型名称
        budget_usd: 预算（美元）
        price_per_1k_tokens: 每千token价格
        batch_size: 批量大小
        dataset_path: 数据集路径
        stratify_by: 分层抽样字段
        max_workers: 最大并发数
    
    Returns:
        评测结果字典
    """
    dataset_info = get_dataset_info(dataset)
    
    # 使用模型价格或用户指定价格
    if price_per_1k_tokens is None:
        price_per_1k_tokens = get_model_price(model)
    
    # 加载数据集
    df = load_dataset_with_fallback(dataset, dataset_path)
    
    # 自动选择分层字段
    if stratify_by is None:
        stratify_by = ["subject"] if "subject" in df.columns else []
    
    # 抽样
    print(f"Budget: ${budget_usd:.2f}, Price per 1k tokens: ${price_per_1k_tokens:.4f}")
    print("Sampling under budget...")
    selected, remaining, cost_tab = stratified_sample(
        df, budget_usd, price_per_1k_tokens, model, stratify_by=stratify_by
    )
    print(f"Selected {len(selected)} samples, remaining budget = ${remaining:.4f}")

    # 推理
    print("Running inference...")
    results = run_inference(selected, df, batch_size, model=model, max_workers=max_workers)

    # 评价
    print("Computing accuracy...")
    acc, per_subject = compute_accuracy(results, df)

    # 报告
    print("" + "="*40)
    print(f"Dataset: {dataset_info['name']}")
    print(f"Model: {model}")
    print(f"Total samples: {len(selected)}")
    print(f"Accuracy: {acc:.4f}")
    
    if len(per_subject) > 1:
        print("Per subject accuracy:")
        for s, a in sorted(per_subject.items()):
            print(f"  {s}: {a:.4f}")

    real_cost = compute_real_cost(results, price_per_1k_tokens)
    total_tokens = sum(r['total_tokens'] for r in results.values())
    print(f"Real total tokens: {total_tokens}")
    print(f"Real cost (USD): ${real_cost:.4f}")
    print("="*40)

    return {
        "dataset": dataset,
        "dataset_name": dataset_info["name"],
        "model": model,
        "accuracy": acc,
        "per_subject": per_subject,
        "n_samples": len(selected),
        "total_tokens": total_tokens,
        "cost_usd": real_cost,
        "budget_usd": budget_usd,
        "results": results,
    }

def run_eval_multiple(
    datasets: List[str] = ["mmlu", "ceval"],
    model: str = "gpt-4.1-mini",
    total_budget_usd: float = 10.0,
    budget_allocation: Optional[Dict[str, float]] = None,
    price_per_1k_tokens: Optional[float] = None,
    batch_size: int = 8,
    max_workers: int = 4
) -> Dict[str, Any]:
    """
    在多个评测集上运行评测
    
    Args:
        datasets: 评测集名称列表
        model: 模型名称
        total_budget_usd: 总预算（美元）
        budget_allocation: 各数据集预算分配
        price_per_1k_tokens: 每千token价格
        batch_size: 批量大小
        max_workers: 最大并发数
    
    Returns:
        综合评测结果字典
    """
    print(f"Running evaluation on {len(datasets)} datasets with total budget ${total_budget_usd:.2f}")
    print("Datasets:", datasets)
    
    # 预算分配
    if budget_allocation is None:
        # 平均分配预算
        per_dataset_budget = total_budget_usd / len(datasets)
        budget_allocation = {ds: per_dataset_budget for ds in datasets}
    else:
        # 验证预算分配
        allocated_sum = sum(budget_allocation.values())
        if abs(allocated_sum - total_budget_usd) > 0.01:
            raise ValueError(f"Budget allocation sum ({allocated_sum}) does not match total budget ({total_budget_usd})")
    
    all_results = {}
    total_cost = 0.0
    
    for dataset in datasets:
        print(f"{'='*50}")
        print(f"Evaluating on {dataset.upper()}")
        print('='*50)
        
        dataset_budget = budget_allocation[dataset]
        
        try:
            result = run_eval_enhanced(
                dataset=dataset,
                model=model,
                budget_usd=dataset_budget,
                price_per_1k_tokens=price_per_1k_tokens,
                batch_size=batch_size,
                max_workers=max_workers
            )
            
            all_results[dataset] = result
            total_cost += result["cost_usd"]
            
        except Exception as e:
            print(f"Error evaluating {dataset}: {e}")
            all_results[dataset] = {"error": str(e)}
    
    # 汇总报告
    print("" + "="*60)
    print("SUMMARY REPORT")
    print("="*60)
    
    successful_evals = {k: v for k, v in all_results.items() if "error" not in v}
    
    if successful_evals:
        print(f"Successfully evaluated {len(successful_evals)} datasets")
        print("Dataset Results:")
        
        for dataset, result in successful_evals.items():
            print(f"  {dataset.upper()}: Accuracy = {result['accuracy']:.4f}, "
                  f"Samples = {result['n_samples']}, Cost = ${result['cost_usd']:.4f}")
        
        # 计算加权平均准确率
        total_samples = sum(r["n_samples"] for r in successful_evals.values())
        weighted_avg_acc = sum(r["accuracy"] * r["n_samples"] for r in successful_evals.values()) / total_samples
        
        print(f"Weighted Average Accuracy: {weighted_avg_acc:.4f}")
        print(f"Total Samples: {total_samples}")
        print(f"Total Cost: ${total_cost:.4f}")
        print(f"Remaining Budget: ${total_budget_usd - total_cost:.4f}")
    
    if len(successful_evals) < len(all_results):
        failed_datasets = [k for k, v in all_results.items() if "error" in v]
        print(f"Failed datasets: {failed_datasets}")
    
    return {
        "all_results": all_results,
        "total_cost": total_cost,
        "total_samples": total_samples if successful_evals else 0,
        "weighted_avg_accuracy": weighted_avg_acc if successful_evals else 0.0,
        "successful_evals": len(successful_evals),
        "failed_evals": len(all_results) - len(successful_evals)
    }


if __name__ == "__main__":
    price_per_1k_tokens = 0.4 / 1000
    
    # 单数据集评测示例
    print("=== Single Dataset Evaluation ===")
    result = run_eval_enhanced(
        dataset="mmlu",
        model="gpt-4.1-mini",
        budget_usd=0.001,
        price_per_1k_tokens=price_per_1k_tokens,
        batch_size=6
    )
    
    # 多数据集评测示例（注释掉，需要时启用）
    # print("=== Multiple Dataset Evaluation ===")
    # results = run_eval_multiple(
    #     datasets=["mmlu", "ceval"],
    #     model="gpt-4.1-mini",
    #     total_budget_usd=0.002,
    #     price_per_1k_tokens=price_per_1k_tokens,
    #     batch_size=6
    # )
