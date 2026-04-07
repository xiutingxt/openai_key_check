"""
Web应用主程序
提供基于FastAPI的Web界面
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from api import register_react_api


# 创建FastAPI应用
app = FastAPI(
    title="LLM检查器Web界面",
    description="OpenAI API密钥和模型检查的Web界面",
    version="1.0.0"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册React API路由（所有接口都在api.py中定义）
register_react_api(app)





def create_app() -> FastAPI:
    """创建FastAPI应用"""
    return app


def run_server(host: str = "127.0.0.1", port: int = 8000, debug: bool = False):
    """运行Web服务器"""
    uvicorn.run(
        "app:app",
        host=host,
        port=port,
        reload=debug,
        log_level="info"
    )


if __name__ == "__main__":
    run_server(debug=True)