#!/usr/bin/env python3
"""
Web服务器启动脚本
提供便捷的Web界面启动方式
"""

import argparse
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from app import run_server, create_app
from config.settings import get_settings


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="LLM检查器Web服务器")
    parser.add_argument("--host", default="127.0.0.1", help="服务器地址 (默认: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="服务器端口 (默认: 8000)")
    parser.add_argument("--debug", action="store_true", help="启用调试模式")
    parser.add_argument("--config", help="配置文件路径")
    parser.add_argument("--create-config", help="创建默认配置文件并退出")
    
    args = parser.parse_args()
    
    # 创建配置文件
    if args.create_config:
        from main_enhanced import create_default_config_file
        create_default_config_file(args.create_config)
        print(f"默认配置文件已创建: {args.create_config}")
        return
    
    try:
        # 加载配置
        if args.config:
            from config.settings import reload_settings
            reload_settings(args.config)
        
        settings = get_settings()
        
        print(f"""
╔══════════════════════════════════════════════════════════════╗
║                    LLM检查器 Web服务器                          ║
╠══════════════════════════════════════════════════════════════╣
║  服务器地址: http://{args.host}:{args.port}                       ║
║  调试模式: {'启用' if args.debug else '禁用'}                           ║
║  配置文件: {args.config or '使用默认配置'}                          ║
╚══════════════════════════════════════════════════════════════╝

🌐 Web界面功能:
  • 仪表板 - 系统状态概览
  • 模型检查 - 多种检查类型
  • 密钥管理 - 批量检查和管理

📊 检查类型:
  • 综合检查 - 全面分析
  • 质量对比 - 模型质量比较
  • 性能基准 - 速度和并发测试
  • 标准评测 - MMLU/C-Eval评测
  • 安全分析 - 安全过滤器检测

按 Ctrl+C 停止服务器
        """)
        
        # 启动服务器
        run_server(host=args.host, port=args.port, debug=args.debug)
        
    except KeyboardInterrupt:
        print("\n👋 服务器已停止")
    except Exception as e:
        print(f"❌ 启动服务器失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()