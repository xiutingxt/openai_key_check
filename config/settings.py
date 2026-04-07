"""
统一配置管理系统
提供全局配置管理、环境变量支持和配置验证
"""

import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class APIConfig:
    """API配置"""
    api_keys: List[str] = field(default_factory=list)
    api_key: str = ""  # 全局API密钥，用于模型检查
    base_url: str = "https://aiproxy.lmzgc.cn:8080/v1"  # 单个基础URL，默认使用代理
    base_urls: List[str] = field(default_factory=list)
    timeout: int = 30
    max_retries: int = 3
    retry_count: int = 2
    concurrent_limit: int = 5


@dataclass
class TestConfig:
    """测试配置"""
    default_models: List[str] = field(default_factory=lambda: [
        "gpt-4", "gpt-3.5-turbo", "gpt-4o", "gpt-4o-mini", "o1", "o3-mini"
    ])
    test_prompts: Dict[str, str] = field(default_factory=lambda: {
        "identity": "你是谁？",
        "simple": "请简单介绍一下人工智能",
        "complex": "请详细解释量子纠缠的原理及其在量子计算中的应用",
        "creative": "请写一首关于春天的现代诗",
        "coding": "请用Python实现一个快速排序算法",
        "reasoning": "如果所有的猫都怕水，而小明家的宠物不怕水，那么小明家的宠物是什么？"
    })
    quality_test_questions: List[str] = field(default_factory=lambda: [
        "请解释什么是机器学习",
        "如何实现一个二叉树遍历",
        "描述一下HTTP协议的工作原理",
        "什么是面向对象编程？举例说明"
    ])


@dataclass
class PerformanceConfig:
    """性能测试配置"""
    speed_test_rounds: int = 5
    concurrency_test_requests: int = 10
    response_time_threshold: float = 5.0  # 秒
    long_context_tokens: int = 8000


@dataclass
class OutputConfig:
    """输出配置"""
    results_dir: str = "./results"
    log_level: str = "INFO"
    save_detailed_logs: bool = True
    export_formats: List[str] = field(default_factory=lambda: ["json", "csv"])


@dataclass
class CacheConfig:
    """缓存配置"""
    memory_max_size: int = 1000
    default_ttl: int = 3600
    cleanup_interval: int = 300
    enable_db_cache: bool = True





@dataclass
class ConcurrencyConfig:
    """并发配置"""
    max_workers: int = 20
    default_timeout: int = 300
    task_queue_size: int = 100


@dataclass
class WebConfig:
    """Web界面配置"""
    host: str = "127.0.0.1"
    port: int = 8000
    debug: bool = False
    static_files: bool = True
    enable_cors: bool = True


@dataclass
class Settings:
    """主配置类"""
    api: APIConfig = field(default_factory=APIConfig)
    test: TestConfig = field(default_factory=TestConfig)
    performance: PerformanceConfig = field(default_factory=PerformanceConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    cache: CacheConfig = field(default_factory=CacheConfig)

    concurrency: ConcurrencyConfig = field(default_factory=ConcurrencyConfig)
    web: WebConfig = field(default_factory=WebConfig)
    
    def __post_init__(self):
        """初始化后处理"""
        self._load_from_env()
        self._validate_config()
        self._ensure_directories()
    
    def _load_from_env(self):
        """从环境变量加载配置"""
        # API配置
        if api_keys := os.getenv("OPENAI_API_KEYS"):
            self.api.api_keys = [key.strip() for key in api_keys.split(",")]
        
        # 优先使用环境变量中的base_url，否则使用默认值
        if base_url := os.getenv("OPENAI_BASE_URL"):
            self.api.base_url = base_url
        if base_urls := os.getenv("OPENAI_BASE_URLS"):
            self.api.base_urls = [url.strip() for url in base_urls.split(",")]
        
        if timeout := os.getenv("API_TIMEOUT"):
            self.api.timeout = int(timeout)
        if max_retries := os.getenv("API_MAX_RETRIES"):
            self.api.max_retries = int(max_retries)
        if concurrent_limit := os.getenv("API_CONCURRENT_LIMIT"):
            self.api.concurrent_limit = int(concurrent_limit)
        
        # 输出配置
        if results_dir := os.getenv("RESULTS_DIR"):
            self.output.results_dir = results_dir
        if log_level := os.getenv("LOG_LEVEL"):
            self.output.log_level = log_level.upper()
        
        # 性能配置
        if speed_rounds := os.getenv("SPEED_TEST_ROUNDS"):
            self.performance.speed_test_rounds = int(speed_rounds)
        if concurrency_requests := os.getenv("CONCURRENCY_TEST_REQUESTS"):
            self.performance.concurrency_test_requests = int(concurrency_requests)
    
    def _validate_config(self):
        """验证配置有效性"""
        # 首先尝试从环境变量获取API密钥
        import os
        if not self.api.api_keys and os.getenv("OPENAI_API_KEY"):
            self.api.api_keys = [os.getenv("OPENAI_API_KEY")]
        
        # 如果没有API密钥，创建一个默认的占位符（用于配置生成）
        if not self.api.api_keys:
            self.api.api_keys = ["your-api-key-here"]
        
        if not self.api.base_urls:
            # 如果没有配置基础URL，使用默认的OpenAI URL
            self.api.base_urls = ["https://api.openai.com/v1"]
        
        if self.api.timeout <= 0:
            self.api.timeout = 30  # 默认30秒超时
        
        if self.api.max_retries < 0:
            self.api.max_retries = 3  # 默认重试3次
        
        if self.performance.speed_test_rounds <= 0:
            self.performance.speed_test_rounds = 3  # 默认3轮测试
        
        if self.performance.concurrency_test_requests <= 0:
            self.performance.concurrency_test_requests = 5  # 默认5个并发请求
    
    def _ensure_directories(self):
        """确保必要的目录存在"""
        results_path = Path(self.output.results_dir)
        results_path.mkdir(parents=True, exist_ok=True)
        
        # 创建子目录
        subdirs = ["logs", "reports", "cache", "exports"]
        for subdir in subdirs:
            (results_path / subdir).mkdir(exist_ok=True)
    
    def get_api_credentials(self) -> List[Dict[str, str]]:
        """获取API凭据列表"""
        credentials = []
        for i, (api_key, base_url) in enumerate(zip(self.api.api_keys, self.api.base_urls)):
            # 如果base_urls数量少于api_keys，使用最后一个base_url
            url = base_url if i < len(self.api.base_urls) else self.api.base_urls[-1]
            credentials.append({
                "api_key": api_key,
                "base_url": url
            })
        return credentials
    
    def get_model_list_for_test(self, test_type: str = "basic") -> List[str]:
        """根据测试类型获取模型列表"""
        if test_type == "basic":
            return self.test.default_models[:3]  # 基础测试用前3个模型
        elif test_type == "comprehensive":
            return self.test.default_models
        elif test_type == "performance":
            return ["gpt-4", "gpt-3.5-turbo", "gpt-4o"]  # 性能测试用常用模型
        else:
            return self.test.default_models
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "api": self.api.__dict__,
            "test": self.test.__dict__,
            "performance": self.performance.__dict__,
            "output": self.output.__dict__,
            "cache": self.cache.__dict__,

            "concurrency": self.concurrency.__dict__,
            "web": self.web.__dict__
        }
    
    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]) -> "Settings":
        """从字典创建配置"""
        return cls(
            api=APIConfig(**config_dict.get("api", {})),
            test=TestConfig(**config_dict.get("test", {})),
            performance=PerformanceConfig(**config_dict.get("performance", {})),
            output=OutputConfig(**config_dict.get("output", {})),
            cache=CacheConfig(**config_dict.get("cache", {})),

            concurrency=ConcurrencyConfig(**config_dict.get("concurrency", {})),
            web=WebConfig(**config_dict.get("web", {}))
        )
    
    @classmethod
    def from_file(cls, config_file: str) -> "Settings":
        """从配置文件加载"""
        import json
        import yaml
        
        config_path = Path(config_file)
        if not config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {config_file}")
        
        with open(config_path, 'r', encoding='utf-8') as f:
            if config_path.suffix.lower() in ['.yaml', '.yml']:
                config_dict = yaml.safe_load(f)
            elif config_path.suffix.lower() == '.json':
                config_dict = json.load(f)
            else:
                raise ValueError(f"不支持的配置文件格式: {config_path.suffix}")
        
        return cls.from_dict(config_dict)
    
    def save_to_file(self, config_file: str):
        """保存配置到文件"""
        import json
        import yaml
        
        config_path = Path(config_file)
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        config_dict = self.to_dict()
        
        with open(config_path, 'w', encoding='utf-8') as f:
            if config_path.suffix.lower() in ['.yaml', '.yml']:
                yaml.dump(config_dict, f, default_flow_style=False, allow_unicode=True)
            elif config_path.suffix.lower() == '.json':
                json.dump(config_dict, f, indent=2, ensure_ascii=False)
            else:
                raise ValueError(f"不支持的配置文件格式: {config_path.suffix}")


# 全局配置实例
settings = Settings()


def get_settings() -> Settings:
    """获取全局配置实例"""
    return settings


def reload_settings(config_file: Optional[str] = None):
    """重新加载配置"""
    global settings
    if config_file:
        settings = Settings.from_file(config_file)
    else:
        settings = Settings()
    return settings


def create_default_config_file(config_file: str = "config.yaml"):
    """创建默认配置文件"""
    default_settings = Settings()
    default_settings.save_to_file(config_file)
    print(f"默认配置文件已创建: {config_file}")


if __name__ == "__main__":
    # 创建默认配置文件
    create_default_config_file()
    
    # 测试配置加载
    print("当前配置:")
    print(f"API密钥数量: {len(settings.api.api_keys)}")
    print(f"基础URL数量: {len(settings.api.base_urls)}")
    print(f"默认模型: {settings.test.default_models}")
    print(f"结果目录: {settings.output.results_dir}")