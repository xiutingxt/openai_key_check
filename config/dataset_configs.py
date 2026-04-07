"""
评测数据集配置

这个文件包含各种评测数据集的配置信息，包括数据集名称、描述、默认路径等。
"""

import os
from typing import Dict, Any
from config.const import PROJECT_DIR

# ============================================================
# 评测数据集配置
# ============================================================

DATASET_CONFIGS: Dict[str, Dict[str, Any]] = {
    "mmlu": {
        "name": "MMLU (Massive Multitask Language Understanding)",
        "description": "涵盖57个学科领域的英文知识问答数据集",
        "default_path": os.path.join(PROJECT_DIR, "assets/datasets/mmlu_test.jsonl"),
        "subjects": ["all"]
    },
    "ceval": {
        "name": "C-Eval",
        "description": "中文综合考试评测数据集",
        "default_path": os.path.join(PROJECT_DIR, "assets/datasets/ceval_test.jsonl"),
        "subjects": ["all"]
    },
    "gsm8k": {
        "name": "GSM8K",
        "description": "小学数学应用题数据集",
        "default_path": os.path.join(PROJECT_DIR, "assets/datasets/gsm8k_test.jsonl"),
        "subjects": ["math"]
    },
    "arc": {
        "name": "ARC (AI2 Reasoning Challenge)",
        "description": "科学推理问答数据集",
        "default_path": os.path.join(PROJECT_DIR, "assets/datasets/arc_test.jsonl"),
        "subjects": ["science"]
    },
    "hellaswag": {
        "name": "HellaSwag",
        "description": "常识推理完形填空数据集",
        "default_path": os.path.join(PROJECT_DIR, "assets/datasets/hellaswag_test.jsonl"),
        "subjects": ["commonsense"]
    }
}

# ============================================================
# 数据集配置工具函数
# ============================================================

def get_dataset_info(dataset_name: str) -> Dict[str, Any]:
    """获取评测集配置信息"""
    if dataset_name not in DATASET_CONFIGS:
        available_datasets = list(DATASET_CONFIGS.keys())
        raise ValueError(f"不支持的评测集: {dataset_name}. 可用的评测集: {available_datasets}")
    
    return DATASET_CONFIGS[dataset_name]

def get_available_datasets() -> list:
    """获取所有可用的评测集列表"""
    return list(DATASET_CONFIGS.keys())

def is_dataset_supported(dataset_name: str) -> bool:
    """检查评测集是否被支持"""
    return dataset_name in DATASET_CONFIGS

def get_dataset_path(dataset_name: str, custom_path: str = None) -> str:
    """获取数据集路径"""
    if custom_path:
        if not os.path.exists(custom_path):
            raise FileNotFoundError(f"数据集路径不存在: {custom_path}")
        return custom_path
    
    dataset_info = get_dataset_info(dataset_name)
    default_path = dataset_info["default_path"]
    
    if not os.path.exists(default_path):
        raise FileNotFoundError(f"默认数据集路径不存在: {default_path}")
    
    return default_path

if __name__ == "__main__":
    # 测试代码
    print("可用的评测数据集:")
    for dataset in get_available_datasets():
        info = get_dataset_info(dataset)
        print(f"  {dataset}: {info['name']}")
        print(f"    描述: {info['description']}")
        print(f"    默认路径: {info['default_path']}")
        print(f"    主题: {info.get('subjects', [])}")