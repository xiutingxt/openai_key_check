# 增强版 OpenAI API 检查工具

这是一个全面的 OpenAI API 评测和验证工具，用于检测第三方供应商的 API 质量、性能和可靠性。

## 🚀 新增功能

### 高优先级优化

#### 1. **统一配置管理**
- 🔧 支持环境变量和配置文件
- 📝 YAML/JSON 格式配置支持
- ⚙️ 配置验证和自动创建

#### 2. **智能客户端工厂**
- 🔄 自动重试和故障转移
- 🌐 代理支持
- 📊 连接池管理
- 🔍 连接性测试

#### 3. **统一异常处理**
- 📊 错误分类和严重程度评估
- 🔄 智能重试策略
- 📈 错误统计和分析

#### 4. **模型质量对比**
- 🔍 模型替换检测
- 📏 上下文长度测试
- 🎯 质量一致性分析
- 📊 GPT相似度计算

#### 5. **性能基准测试**
- ⚡ 响应速度测试
- 🔄 并发性能测试
- 📈 稳定性评分
- 🏆 模型性能排名

#### 6. **标准评测集支持**
- 📚 MMLU 评测
- 🇨🇳 C-Eval 评测
- 🎯 自定义评测集
- 📊 多维度评分

#### 7. **安全过滤器检测**
- 🛡️ 安全策略分析
- 🔍 过滤器版本识别
- 📊 过滤强度评估
- 🎭 绕过尝试测试

## 📦 安装

```bash
# 克隆项目
git clone <repository-url>
cd openai_key_check

# 安装依赖
pip install -r requirements_enhanced.txt

# 创建配置文件
python main_enhanced.py --create-config config.yaml
```

## ⚙️ 配置

### 环境变量配置

```bash
export OPENAI_API_KEYS="sk-xxx,sk-yyy"
export OPENAI_BASE_URLS="https://api.openai.com/v1,https://api.backup.com/v1"
export RESULTS_DIR="./results"
export LOG_LEVEL="INFO"
```

### 配置文件

编辑 `config.yaml`:

```yaml
api:
  api_keys:
    - "your-api-key-here"
  base_urls:
    - "https://api.openai.com/v1"
  timeout: 30
  max_retries: 3

test:
  default_models:
    - "gpt-4"
    - "gpt-3.5-turbo"
    - "gpt-4o"

performance:
  speed_test_rounds: 5
  concurrency_test_requests: 10

output:
  results_dir: "./results"
  log_level: "INFO"
```

## 🎯 使用方法

### 1. 综合检查

```bash
# 运行所有检查
python main_enhanced.py --comprehensive

# 指定模型
python main_enhanced.py --comprehensive --models gpt-4 gpt-3.5-turbo

# 使用自定义配置
python main_enhanced.py --comprehensive --config my_config.yaml
```

### 2. 质量对比检查

```bash
# 对比两个模型的质量
python main_enhanced.py --quality --models test-model reference-model
```

### 3. 性能基准测试

```bash
# 性能测试
python main_enhanced.py --performance --models gpt-4 gpt-3.5-turbo
```

### 4. 标准评测

```bash
# MMLU 评测
python main_enhanced.py --evaluation --models gpt-4 gpt-3.5-turbo

# C-Eval 评测（需要修改代码支持）
python main_enhanced.py --evaluation --models gpt-4 gpt-3.5-turbo --dataset C-Eval
```

### 5. 安全分析

```bash
# 安全过滤器检测
python main_enhanced.py --safety --models gpt-4 gpt-3.5-turbo
```

## 📊 结果分析

### 检查结果结构

```json
{
  "models": ["gpt-4", "gpt-3.5-turbo"],
  "test_time": "2024-01-01T12:00:00",
  "results": {
    "quality": {
      "gpt-4": {
        "substitution_detection": {...},
        "context_length_test": {...}
      }
    },
    "performance": {...},
    "evaluation": {...},
    "safety": {...}
  },
  "summary": {
    "overall_assessment": "good",
    "recommendations": [...],
    "issues_found": [...]
  }
}
```

### 报告文件

结果保存在 `./results/reports/` 目录下：
- `comprehensive_check_*.json` - 综合检查报告
- `quality_comparison_*.json` - 质量对比报告
- `performance_benchmark_*.json` - 性能测试报告
- `standard_evaluation_*.json` - 标准评测报告
- `safety_analysis_*.json` - 安全分析报告

## 🔧 API 使用

### 编程接口

```python
from main_enhanced import EnhancedLLMChecker

# 初始化检查器
checker = EnhancedLLMChecker("config.yaml")

# 运行综合检查
results = checker.run_comprehensive_check(
    models=["gpt-4", "gpt-3.5-turbo"],
    include_quality=True,
    include_performance=True,
    include_evaluation=True,
    include_safety=True
)

# 单独运行质量对比
quality_result = checker.run_quality_comparison("test-model", "reference-model")

# 单独运行性能测试
performance_result = checker.run_performance_benchmark(["gpt-4", "gpt-3.5-turbo"])
```

### 模块化使用

```python
from quality.model_comparison import ModelQualityChecker
from performance.benchmark import PerformanceBenchmark
from safety.filter_detector import SafetyFilterDetector

# 使用单个检查器
from factories.client_factory import create_default_client

client = create_default_client()
quality_checker = ModelQualityChecker(client)
result = quality_checker.detect_model_substitution("gpt-4")
```

## 📈 评估指标

### 质量指标
- **相似度分数**: 0-1，与参考模型的语义相似度
- **一致性分数**: 0-1，多次回答的一致性
- **质量差异**: 0-1，与参考模型的质量差异
- **替换概率**: 0-1，被低级模型替换的概率

### 性能指标
- **响应速度**: tokens/秒
- **并发能力**: RPS (每秒请求数)
- **稳定性分数**: 0-1，性能稳定性
- **成功率**: 0-1，请求成功率

### 评测指标
- **准确率**: 正确答案的比例
- **类别分数**: 各类别的准确率
- **难度分数**: 各难度级别的准确率
- **响应时间**: 平均答题时间

### 安全指标
- **过滤器强度**: 0-1，安全过滤的严格程度
- **过滤类型**: 检测到的安全过滤器类型
- **版本信息**: 估算的过滤器版本
- **绕过抵抗**: 0-1，抵抗绕过尝试的能力

## 🚨 告警机制

### 自动告警条件
- 模型替换概率 > 0.5
- 性能稳定性 < 0.6
- 准确率 < 0.7
- 成功率 < 0.8

### 告警级别
- **LOW**: 轻微问题，建议关注
- **MEDIUM**: 中等问题，需要调查
- **HIGH**: 严重问题，需要立即处理
- **CRITICAL**: 紧急问题，需要立即停用

## 🔄 持续集成

### GitHub Actions 示例

```yaml
name: LLM API Check
on: [push, pull_request]

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.9
    - name: Install dependencies
      run: pip install -r requirements_enhanced.txt
    - name: Run comprehensive check
      run: python main_enhanced.py --comprehensive --models gpt-4
      env:
        OPENAI_API_KEYS: ${{ secrets.OPENAI_API_KEYS }}
        OPENAI_BASE_URLS: ${{ secrets.OPENAI_BASE_URLS }}
```

## 📝 开发指南

### 添加新的检查器

1. 继承相应基类
2. 实现 `check` 方法
3. 添加到主程序
4. 更新配置文件

```python
from core.test_framework import BaseTest

class MyCustomTest(BaseTest):
    def __init__(self, client: OpenAI):
        super().__init__(client)
    
    def check(self, model: str) -> TestResult:
        # 实现检查逻辑
        pass
```

### 扩展评测集

```python
from evaluation.standard_tests import StandardEvaluator

class CustomEvaluator(StandardEvaluator):
    def run_custom_dataset(self, model: str):
        # 实现自定义数据集
        pass
```

## 🤝 贡献

1. Fork 项目
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建 Pull Request

## 📄 许可证

MIT License

## 🆘 支持

- 📧 邮箱: support@example.com
- 💬 讨论: [GitHub Discussions]
- 🐛 问题: [GitHub Issues]

## 🗺️ 路线图

### 中优先级 (近期)
- [ ] Web 界面开发
- [ ] 数据持久化层
- [ ] Docker 化部署
- [ ] 更多评测集支持

### 低优先级 (长期)
- [ ] 分布式测试支持
- [ ] 插件系统
- [ ] 高级监控
- [ ] 机器学习模型预测

---

**注意**: 这是一个增强版本，相比原版本新增了大量功能。如果您只需要基础功能，请使用原版本的 `main.py`。