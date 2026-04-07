# 中优先级优化使用指南

## 概述

中优先级优化为LLM检查器添加了以下核心功能：

1. **日志和监控系统** - 结构化日志记录和实时监控
2. **结果缓存机制** - 内存和数据库双层缓存
3. **并发处理优化** - 异步任务处理和批量操作
4. **Web界面开发** - 基于FastAPI的现代化Web界面

## 1. 日志和监控系统

### 功能特性

- **结构化日志**: JSON格式的日志记录，便于分析和查询
- **性能监控**: API调用耗时、成功率、Token使用量等指标
- **实时仪表板**: Rich库驱动的美观命令行界面
- **指标收集**: 自动收集和汇总系统运行指标

### 使用方法

```python
from monitoring.logger import get_monitoring_system, init_monitoring

# 初始化监控系统
monitoring = init_monitoring("my_checker")

# 记录API调用性能
monitoring.performance_logger.log_api_call(
    model="gpt-4",
    operation="chat_completion",
    duration=2.5,
    tokens=150,
    success=True
)

# 显示监控仪表板
monitoring.display_metrics_dashboard()

# 导出指标数据
metrics_file = monitoring.export_metrics()
```

### 配置选项

在配置文件中添加：

```yaml
monitoring:
  enable_metrics: true
  metrics_retention: 86400
  enable_performance_logs: true
  dashboard_refresh_interval: 5
```

## 2. 结果缓存机制

### 功能特性

- **双层缓存**: 内存缓存 + SQLite数据库缓存
- **智能过期**: TTL支持和自动过期清理
- **缓存装饰器**: 简化API响应缓存
- **统计监控**: 缓存命中率和使用情况统计

### 使用方法

```python
from cache.cache_manager import cache_api_response, get_cache_manager

# 使用装饰器缓存API响应
@cache_api_response(ttl=3600, key_prefix="openai_")
def call_openai_api(prompt, model):
    # API调用逻辑
    return response

# 手动缓存操作
cache = get_cache_manager()

# 设置缓存
cache.set("key", value, ttl=1800)

# 获取缓存
result = cache.get("key")

# 生成缓存键
cache_key = cache.generate_cache_key(prompt, model)
```

### 配置选项

```yaml
cache:
  memory_max_size: 1000
  default_ttl: 3600
  cleanup_interval: 300
  enable_db_cache: true
```

## 3. 并发处理优化

### 功能特性

- **异步任务处理**: 基于asyncio的高效并发
- **批量操作**: 支持大规模并发任务执行
- **重试机制**: 智能重试和错误处理
- **流式处理**: 支持数据流式并发处理

### 使用方法

```python
from concurrency.async_processor import get_async_processor, run_concurrently

# 获取异步处理器
processor = get_async_processor()

# 执行单个异步任务
result = await processor.execute_task(
    func=my_function,
    arg1, arg2,
    task_id="task_001"
)

# 批量并发执行
tasks = [
    (func1, (arg1,), {}),
    (func2, (arg2,), {}),
    (func3, (arg3,), {})
]
results = await run_concurrently(tasks, max_concurrency=5)

# 带重试的执行
result = await processor.execute_with_retry(
    func=unreliable_function,
    max_retries=3,
    retry_delay=1.0
)
```

### 配置选项

```yaml
concurrency:
  max_workers: 20
  default_timeout: 300
  task_queue_size: 100
```

## 4. Web界面开发

### 功能特性

- **现代化界面**: Bootstrap 5 + Font Awesome图标
- **实时监控**: WebSocket实时数据更新
- **多步骤向导**: 直观的检查配置流程
- **结果可视化**: 图表和统计展示

### 启动Web服务器

```bash
# 使用默认配置启动
python web_server.py

# 自定义配置
python web_server.py --host 0.0.0.0 --port 8080 --debug

# 使用配置文件
python web_server.py --config my_config.yaml
```

### Web界面功能

#### 1. 仪表板 (`/`)
- 实时系统状态监控
- 活跃任务和完成情况
- API调用统计
- 快速操作入口

#### 2. 模型检查 (`/check`)
- 5种检查类型选择
- 可视化模型选择
- 实时进度跟踪
- 结果导出功能

#### 3. 系统监控 (`/monitoring`)
- 性能指标图表
- 缓存状态监控
- 系统日志查看
- 实时数据刷新

### API端点

```python
# 启动检查任务
POST /api/check/start
{
    "models": ["gpt-4", "gpt-3.5-turbo"],
    "check_type": "comprehensive",
    "config_file": "config.yaml"
}

# 查询任务状态
GET /api/check/status/{task_id}

# 获取检查结果
GET /api/check/result/{task_id}

# 获取系统指标
GET /api/monitoring/metrics

# 获取仪表板数据
GET /api/monitoring/dashboard
```

### 配置选项

```yaml
web:
  host: "127.0.0.1"
  port: 8000
  debug: false
  static_files: true
  enable_cors: true
```

## 5. 集成使用示例

### 完整的增强检查器

```python
from main_enhanced import EnhancedLLMChecker
from monitoring.logger import init_monitoring
from concurrency.async_processor import get_async_processor

# 初始化系统
monitoring = init_monitoring("enhanced_checker")
checker = EnhancedLLMChecker("config.yaml")
processor = get_async_processor()

# 运行综合检查
async def run_enhanced_check():
    models = ["gpt-4", "gpt-3.5-turbo", "gpt-4o"]
    
    # 并发执行多种检查
    tasks = [
        (checker.run_quality_comparison, (models[0], models[1]), {}),
        (checker.run_performance_benchmark, (models,), {}),
        (checker.run_safety_analysis, (models,), {})
    ]
    
    results = await run_concurrently(tasks, max_concurrency=3)
    
    # 显示监控仪表板
    monitoring.display_metrics_dashboard()
    
    return results

# 运行检查
import asyncio
results = asyncio.run(run_enhanced_check())
```

### Web界面集成

```python
from web.app import create_app
from uvicorn import run

# 创建FastAPI应用
app = create_app()

# 启动Web服务器
if __name__ == "__main__":
    run(
        app,
        host="127.0.0.1",
        port=8000,
        reload=True
    )
```

## 6. 性能优化建议

### 缓存策略

1. **API响应缓存**: 对重复的API调用启用缓存
2. **结果缓存**: 大型检查结果使用数据库缓存
3. **智能TTL**: 根据数据特性设置不同的过期时间

### 并发优化

1. **合理并发数**: 根据API限制设置合适的并发数
2. **批量处理**: 使用批量操作减少API调用开销
3. **异步优先**: 优先使用异步处理提高效率

### 监控优化

1. **关键指标**: 重点监控API调用成功率和响应时间
2. **告警设置**: 设置关键指标的告警阈值
3. **定期清理**: 定期清理过期的日志和缓存数据

## 7. 故障排除

### 常见问题

1. **缓存问题**: 检查缓存目录权限和磁盘空间
2. **并发问题**: 确认API限制和并发设置
3. **Web界面问题**: 检查端口占用和防火墙设置

### 调试方法

```python
# 启用详细日志
import logging
logging.basicConfig(level=logging.DEBUG)

# 检查缓存状态
from cache.cache_manager import get_cache_manager
cache = get_cache_manager()
print(cache.get_stats())

# 检查并发状态
from concurrency.async_processor import get_async_processor
processor = get_async_processor()
print(processor.get_stats())
```

## 8. 下一步计划

中优先级优化完成后，可以考虑：

1. **低优先级优化**:
   - 插件系统
   - 数据导出格式扩展
   - 自动化测试集成
   - 文档生成

2. **高级功能**:
   - 机器学习模型预测
   - 分布式处理支持
   - 云原生部署
   - 高级安全功能

通过这些中优先级优化，LLM检查器现在具备了企业级应用所需的核心功能，包括监控、缓存、并发处理和Web界面。