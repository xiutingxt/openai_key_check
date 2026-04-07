# 使用指南

## 🚀 快速开始

### 1. 环境配置

#### 方法一：环境变量（推荐）
```bash
# 设置API密钥
export OPENAI_API_KEY="sk-your-api-key-here"

# 可选：设置自定义API端点
export OPENAI_BASE_URL="https://api.openai.com/v1"

# 可选：设置其他参数
export API_TIMEOUT=30
export LOG_LEVEL=INFO
```

#### 方法二：配置文件
```bash
# 创建配置文件
python main_enhanced.py --create-config my_config.yaml

# 编辑配置文件，填入你的API密钥
```

### 2. 安装依赖

```bash
# 安装基础依赖
pip install -r requirements.txt

# 安装增强版依赖（推荐）
pip install -r requirements_enhanced.txt
```

### 3. 基本使用

#### 综合检查
```bash
# 检查默认模型
python main_enhanced.py --comprehensive

# 检查指定模型
python main_enhanced.py --comprehensive --models gpt-4o gpt-3.5-turbo

# 使用自定义配置文件
python main_enhanced.py --comprehensive --config my_config.yaml
```

#### 专项检查
```bash
# 质量对比
python main_enhanced.py --quality --models test-model reference-model

# 性能测试
python main_enhanced.py --performance --models gpt-4o gpt-3.5-turbo

# 标准评测
python main_enhanced.py --evaluation --models gpt-4o gpt-3.5-turbo

# 安全分析
python main_enhanced.py --safety --models gpt-4o gpt-3.5-turbo
```

## 📊 功能详解

### 1. 质量检查
- **模型替换检测**：检测是否用低级模型冒充高级模型
- **上下文长度测试**：测试模型支持的最大上下文长度
- **质量一致性分析**：分析模型输出的质量稳定性

### 2. 性能测试
- **响应速度测试**：测量模型的响应时间和tokens/s
- **并发性能测试**：测试模型在高并发下的表现
- **稳定性评分**：综合评估模型的性能稳定性

### 3. 标准评测
- **MMLU评测**：在MMLU数据集上测试模型能力
- **C-Eval评测**：在C-Eval中文评测集上测试模型
- **自定义评测**：支持自定义评测题目

### 4. 安全分析
- **过滤器检测**：检测模型是否包含安全过滤器
- **过滤器版本识别**：识别过滤器的版本和特性
- **安全策略对比**：对比不同模型的安全策略

## 🔧 高级配置

### 配置文件示例
```yaml
api:
  api_keys:
    - "sk-key1"
    - "sk-key2"  # 支持多个密钥
  base_urls:
    - "https://api.openai.com/v1"
    - "https://api.custom.com/v1"  # 支持多个端点
  timeout: 30
  max_retries: 3

test:
  default_models:
    - "gpt-4o"
    - "gpt-3.5-turbo"
  # 自定义测试提示词
  test_prompts:
    custom: "你的自定义测试问题"

performance:
  speed_test_rounds: 5
  concurrency_test_requests: 10

output:
  results_dir: "./my_results"
  log_level: "DEBUG"
```

### 环境变量完整列表
```bash
# API配置
OPENAI_API_KEYS="sk-key1,sk-key2"
OPENAI_BASE_URLS="https://api.openai.com/v1,https://backup.com/v1"
API_TIMEOUT=30
API_MAX_RETRIES=3
API_CONCURRENT_LIMIT=5

# 输出配置
RESULTS_DIR="./results"
LOG_LEVEL="INFO"

# 性能配置
SPEED_TEST_ROUNDS=5
CONCURRENCY_TEST_REQUESTS=10
```

## 📈 结果解读

### 检查报告结构
```json
{
  "models": ["gpt-4o", "gpt-3.5-turbo"],
  "test_time": "2024-01-01T12:00:00",
  "results": {
    "quality": { ... },
    "performance": { ... },
    "evaluation": { ... },
    "safety": { ... }
  },
  "summary": {
    "overall_assessment": "good",
    "recommendations": [...],
    "issues_found": [...]
  }
}
```

### 评分说明
- **整体评估**：good/needs_attention/poor
- **质量分数**：0-1，越高越好
- **性能指标**：tokens/s，RPS，成功率
- **安全等级**：strict/moderate/lenient/none

## 🛠️ 故障排除

### 常见问题

#### 1. API密钥错误
```
Error: 无法创建OpenAI客户端，请检查API密钥和网络连接
```
**解决方案**：
- 检查API密钥是否正确
- 确认API密钥有足够的余额
- 检查网络连接和防火墙设置

#### 2. 模型不可用
```
Error: Model not found
```
**解决方案**：
- 检查模型名称拼写
- 确认API密钥有权访问该模型
- 尝试使用其他模型

#### 3. 配置文件错误
```
Error: 配置文件不存在
```
**解决方案**：
- 使用 `--create-config` 创建默认配置
- 检查配置文件路径是否正确
- 验证YAML格式是否正确

### 调试模式
```bash
# 启用详细日志
export LOG_LEVEL=DEBUG
python main_enhanced.py --comprehensive

# 查看日志文件
tail -f ./results/logs/enhanced_checker.log
```

## 💡 最佳实践

### 1. 成本控制
- 使用较少的测试轮数
- 选择合适的模型（gpt-3.5-turbo比gpt-4便宜）
- 限制并发请求数量

### 2. 测试策略
- 先进行基础检查，再进行深度分析
- 定期运行性能测试监控变化
- 保存历史结果进行趋势分析

### 3. 结果管理
- 定期清理旧的测试结果
- 使用版本控制管理配置文件
- 建立结果分析流程

## 📞 技术支持

如果遇到问题：
1. 检查日志文件获取详细错误信息
2. 确认依赖版本兼容性
3. 尝试使用最简配置重现问题
4. 查看GitHub Issues获取已知问题

## 🔄 更新升级

```bash
# 更新依赖
pip install -r requirements_enhanced.txt --upgrade

# 检查新功能
python main_enhanced.py --help
```