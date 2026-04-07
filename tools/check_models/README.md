# OpenAI模型参数检查工具

这个目录包含了用于检查OpenAI模型参数支持情况的工具。

## 文件说明

### 1. `check_params_chat.py` - Chat Completions API参数检查器

**适用模型**: GPT系列模型 (gpt-4, gpt-3.5-turbo等)

**功能**: 检查Chat Completions API支持的参数

**支持的参数检查**:
- `logprobs` - 对数概率参数
- `frequency_penalty` - 频率惩罚参数  
- `max_tokens` / `max_completion_tokens` - token限制参数
- `n` - 多响应参数
- `reasoning_effort` - 推理努力程度参数

**主要类**:
- `ChatCompletionService` - Chat API服务封装
- `ParameterChecker` - 参数检查器基类
- 各种具体的检查器类 (继承自ParameterChecker)

### 2. `check_param_responses.py` - Responses API参数检查器

**适用模型**: O系列模型 (o1, o3等)

**功能**: 检查Responses API支持的参数

**支持的参数检查**:
- `background` - 后台执行参数
- `conversation` - 对话上下文参数
- `instructions` - 系统指令参数
- `max_output_tokens` - 输出token限制
- `max_tool_calls` - 最大工具调用次数
- `previous_response_id` - 前一个响应ID
- `prompt_cache_key` - 提示缓存参数
- `summary` - 摘要参数
- `temperature` - 温度参数
- `top_logprobs` - 顶部对数概率
- `top_p` - 核采样参数
- `include` - 包含字段参数

**主要类**:
- `ResponsesService` - Responses API服务封装（增强版，包含参数验证和错误处理）
- `ParameterChecker` - 参数检查器基类
- `ParameterCheckManager` - 参数检查管理器（统一管理所有检查器）
- `ParameterCheckRunner` - 参数检查运行器（支持顺序和并行执行）
- 各种具体的检查器类 (继承自ParameterChecker)

**高级功能**:
- 🔄 **并行执行**: 支持多线程并行检查独立参数
- 📊 **详细报告**: 生成包含统计信息的汇总报告
- 💾 **结果保存**: 自动保存检查结果到JSON文件
- ⚡ **智能重试**: 内置重试机制和错误恢复
- 🎯 **参数验证**: 严格的参数验证和类型检查

### 3. `example_usage.py` - 使用示例

演示如何使用两个参数检查工具的完整示例脚本。

## 优化说明

### 原始问题
- `check_param_responses.py` 采用函数式编程，结构不清晰
- 缺少统一的错误处理
- 代码重复较多
- 缺少参数验证

### 优化后的改进

1. **面向对象设计**: 采用与`check_params_chat.py`相同的面向对象模式
2. **统一的服务封装**: 创建`ResponsesService`类封装API调用
3. **基类设计**: 使用`ParameterChecker`基类提供统一接口
4. **错误处理**: 统一的异常处理和错误日志
5. **参数验证**: 在服务层添加参数验证
6. **代码复用**: 减少重复代码，提高可维护性

### 是否合并两个脚本？

**不建议合并**，原因如下：

1. **API端点不同**: 
   - Chat Completions API (`client.chat.completions.create`)
   - Responses API (`client.responses.create`)
   
2. **参数支持不同**: 两个API支持的参数集合有很大差异

3. **适用模型不同**: 
   - Chat API适用于GPT系列模型
   - Responses API适用于O系列模型

4. **响应格式不同**: 两个API返回的数据结构不同

5. **维护性**: 分离便于独立维护和扩展

## 使用方法

### 1. 直接运行检查脚本

```bash
# 检查Chat模型参数
python check_params_chat.py

# 检查Responses模型参数  
python check_param_responses.py
```

### 2. 使用示例脚本

```bash
# 运行完整示例
python example_usage.py
```

### 3. 在代码中使用

```python
from openai import OpenAI
from check_params_chat import ChatCompletionService, LogProbsChecker
from check_param_responses import ResponsesService, BackgroundChecker

# Chat API检查
client = OpenAI(api_key="your-api-key")
chat_service = ChatCompletionService(client)
logprobs_checker = LogProbsChecker(chat_service)
is_supported = logprobs_checker.check("gpt-4")

# Responses API检查
responses_service = ResponsesService(client)
background_checker = BackgroundChecker(responses_service)
is_supported = background_checker.check("o3-mini")
```

## 扩展新的参数检查器

要添加新的参数检查器，只需继承`ParameterChecker`基类并实现`check`方法：

```python
class NewParameterChecker(ParameterChecker):
    """新参数检查器"""
    
    def check(self, model: str) -> bool:
        """检查新参数是否有效"""
        try:
            response = self.service.create_response(
                model, 
                "测试提示", 
                new_parameter="test_value"
            )
            # 验证响应
            is_valid = self._validate_response(response)
            print(f'param new_parameter is {"valid" if is_valid else "invalid"}')
            return is_valid
        except Exception as e:
            print(f'Error checking new_parameter: {e}')
            return False
```

## 注意事项

1. **API密钥**: 确保设置了正确的`OPENAI_API_KEY`和`OPENAI_BASE_URL`
2. **模型可用性**: 某些参数可能只在特定模型上可用
3. **网络连接**: 检查过程中需要稳定的网络连接
4. **API限制**: 注意API的速率限制和费用

## 依赖项

- `openai` Python包
- 项目内的`config.const`模块
- 项目内的`utils`模块 (仅Chat API需要)