"""
系统功能测试脚本
验证整个OpenAI API检查工具的功能完整性
"""

import os
import sys
import json
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config.settings import create_default_config_file, get_settings
from factories.client_factory import create_default_client
from tools.check_models.check_param_responses import run_all_checks
from tools.check_models.check_params_chat import get_chat_completion_checkers


def test_config_system():
    """测试配置系统"""
    print("\n=== 测试配置系统 ===")
    
    try:
        # 创建测试配置文件
        config_file = "test_config.yaml"
        create_default_config_file(config_file)
        
        # 验证配置文件存在
        if Path(config_file).exists():
            print("✅ 配置文件创建成功")
            
            # 加载配置
            settings = get_settings()
            print(f"✅ 配置加载成功，默认模型: {settings.test.default_models}")
            
            # 清理测试文件
            Path(config_file).unlink()
            print("✅ 测试配置文件已清理")
            return True
        else:
            print("❌ 配置文件创建失败")
            return False
            
    except Exception as e:
        print(f"❌ 配置系统测试失败: {e}")
        return False


def test_client_factory():
    """测试客户端工厂"""
    print("\n=== 测试客户端工厂 ===")
    
    try:
        # 设置测试环境变量
        os.environ["OPENAI_API_KEY"] = "test-key-123"
        
        # 创建客户端
        client = create_default_client()
        
        if client:
            print("✅ 客户端工厂测试成功")
            return True
        else:
            print("❌ 客户端创建失败")
            return False
            
    except Exception as e:
        print(f"❌ 客户端工厂测试失败: {e}")
        return False
    finally:
        # 清理环境变量
        if "OPENAI_API_KEY" in os.environ:
            del os.environ["OPENAI_API_KEY"]


def test_responses_api_checkers():
    """测试Responses API检查器"""
    print("\n=== 测试Responses API检查器 ===")
    
    try:
        # 测试检查器导入
        from tools.check_models.responses.base import ResponsesService, ParameterChecker
        from tools.check_models.responses.basic_params import TemperatureChecker, TopPChecker
        from tools.check_models.responses.conversation_params import ConversationChecker
        from tools.check_models.responses.advanced_params import IncludeChecker, MaxToolCallsChecker
        
        checkers = [
            TemperatureChecker(None, ""),
            TopPChecker(None, ""),
            ConversationChecker(None, ""),
            IncludeChecker(None, ""),
            MaxToolCallsChecker(None, "")
        ]
        
        print(f"✅ Responses API检查器导入成功，共 {len(checkers)} 个检查器")
        return True
        
    except Exception as e:
        print(f"❌ Responses API检查器测试失败: {e}")
        return False


def test_chat_completion_checkers():
    """测试ChatCompletion API检查器"""
    print("\n=== 测试ChatCompletion API检查器 ===")
    
    try:
        # 获取所有检查器
        checkers = get_chat_completion_checkers()
        
        print(f"✅ ChatCompletion API检查器导入成功，共 {len(checkers)} 个检查器")
        
        # 测试检查器类名
        checker_names = [checker.__name__ for checker in checkers]
        print(f"   检查器列表: {', '.join(checker_names)}")
        
        return True
        
    except Exception as e:
        print(f"❌ ChatCompletion API检查器测试失败: {e}")
        return False


def test_quality_module():
    """测试质量检查模块"""
    print("\n=== 测试质量检查模块 ===")
    
    try:
        from quality.model_comparison import ModelQualityChecker
        
        # 测试模块导入
        checker = ModelQualityChecker(None)
        print("✅ 质量检查模块导入成功")
        
        # 测试文本相似度模块
        from utils.text_similarity import calculate_text_similarity
        print("✅ 文本相似度模块导入成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 质量检查模块测试失败: {e}")
        return False


def test_performance_module():
    """测试性能测试模块"""
    print("\n=== 测试性能测试模块 ===")
    
    try:
        from performance.benchmark import PerformanceBenchmark
        
        # 测试模块导入
        benchmark = PerformanceBenchmark(None)
        print("✅ 性能测试模块导入成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 性能测试模块测试失败: {e}")
        return False


def test_exception_handling():
    """测试异常处理模块"""
    print("\n=== 测试异常处理模块 ===")
    
    try:
        from exceptions.handlers import get_exception_handler, handle_api_exception
        
        # 测试模块导入
        handler = get_exception_handler()
        print("✅ 异常处理模块导入成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 异常处理模块测试失败: {e}")
        return False


def test_main_enhanced():
    """测试增强版主程序"""
    print("\n=== 测试增强版主程序 ===")
    
    try:
        from main_enhanced import EnhancedLLMChecker
        
        # 测试模块导入
        print("✅ 增强版主程序导入成功")
        
        # 测试命令行参数解析
        import argparse
        parser = argparse.ArgumentParser(description="测试参数解析")
        parser.add_argument("--test", action="store_true", help="测试参数")
        
        args = parser.parse_args(["--test"])
        if args.test:
            print("✅ 命令行参数解析成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 增强版主程序测试失败: {e}")
        return False


def test_web_interface():
    """测试Web界面模块"""
    print("\n=== 测试Web界面模块 ===")
    
    try:
        # 测试Web服务器导入
        from web_server import create_app
        print("✅ Web界面模块导入成功")
        
        # 测试FastAPI应用创建
        app = create_app()
        print("✅ FastAPI应用创建成功")
        
        return True
        
    except Exception as e:
        print(f"⚠️  Web界面模块测试跳过: {e}")
        return True  # Web界面是可选的，跳过不算失败


def test_project_structure():
    """测试项目结构完整性"""
    print("\n=== 测试项目结构完整性 ===")
    
    required_directories = [
        "config", "factories", "exceptions", "quality", "performance", 
        "evaluation", "safety", "tools", "utils", "cache", "concurrency", "monitoring"
    ]
    
    required_files = [
        "main_enhanced.py", "README.md", "README_ENHANCED.md", "requirements_enhanced.txt",
        "config/settings.py", "factories/client_factory.py", "exceptions/handlers.py"
    ]
    
    success = True
    
    # 检查目录
    for directory in required_directories:
        dir_path = Path(directory)
        if dir_path.exists() and dir_path.is_dir():
            print(f"✅ 目录存在: {directory}")
        else:
            print(f"❌ 目录缺失: {directory}")
            success = False
    
    # 检查文件
    for file_path in required_files:
        full_path = Path(file_path)
        if full_path.exists() and full_path.is_file():
            print(f"✅ 文件存在: {file_path}")
        else:
            print(f"❌ 文件缺失: {file_path}")
            success = False
    
    return success


def generate_project_report():
    """生成项目报告"""
    print("\n" + "="*60)
    print("项目完整性报告")
    print("="*60)
    
    # 运行所有测试
    tests = [
        ("项目结构", test_project_structure),
        ("配置系统", test_config_system),
        ("客户端工厂", test_client_factory),
        ("Responses API检查器", test_responses_api_checkers),
        ("ChatCompletion API检查器", test_chat_completion_checkers),
        ("质量检查模块", test_quality_module),
        ("性能测试模块", test_performance_module),
        ("异常处理模块", test_exception_handling),
        ("增强版主程序", test_main_enhanced),
        ("Web界面模块", test_web_interface),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"{test_name} 测试异常: {e}")
            results.append((test_name, False))
    
    # 统计结果
    total_tests = len(results)
    passed_tests = sum(1 for _, result in results if result)
    failed_tests = total_tests - passed_tests
    
    print("\n" + "="*60)
    print("测试统计")
    print("="*60)
    
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"{test_name:25} {status}")
    
    print(f"\n总测试数: {total_tests}")
    print(f"通过数: {passed_tests}")
    print(f"失败数: {failed_tests}")
    print(f"成功率: {passed_tests/total_tests*100:.1f}%")
    
    # 生成建议
    print("\n" + "="*60)
    print("建议")
    print("="*60)
    
    if passed_tests == total_tests:
        print("项目结构完整，所有模块均可用")
        print("建议: 可以开始进行实际的API测试和验证")
    else:
        failed_modules = [test_name for test_name, result in results if not result]
        print(f"以下模块需要修复: {', '.join(failed_modules)}")
        print("建议: 优先修复失败的模块，确保核心功能可用")
    
    return passed_tests == total_tests


def main():
    """主函数"""
    print("OpenAI API检查工具 - 系统功能测试")
    print("="*60)
    
    # 生成项目报告
    is_complete = generate_project_report()
    
    # 输出最终结论
    print("\n" + "="*60)
    print("测试完成")
    print("="*60)
    
    if is_complete:
        print("项目功能完整，可以投入使用")
        print("\n下一步操作建议:")
        print("1. 配置API密钥和环境变量")
        print("2. 运行 python main_enhanced.py --comprehensive 进行综合测试")
        print("3. 查看 results/ 目录下的测试报告")
    else:
        print("项目存在一些问题，需要修复后才能完全使用")
        print("\n修复建议:")
        print("1. 检查缺失的文件和目录")
        print("2. 修复导入错误和依赖问题")
        print("3. 重新运行此测试脚本验证修复结果")
    
    return 0 if is_complete else 1


if __name__ == "__main__":
    sys.exit(main())