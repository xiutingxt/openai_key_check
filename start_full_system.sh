#!/bin/bash

# 完整系统启动脚本 (后端 + 前端)

echo "========================================"
echo "   OpenAI Key Checker 完整系统启动"
echo "========================================"
echo

# 检查Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3未安装，请先安装Python3"
    exit 1
fi

# 检查Node.js
if ! command -v node &> /dev/null; then
    echo "❌ Node.js未安装，请先安装Node.js"
    exit 1
fi

echo "✅ 环境检查通过"
echo

# 设置API密钥（如果未设置）
if [ -z "$OPENAI_API_KEY" ]; then
    echo "⚠️  未设置OPENAI_API_KEY环境变量"
    echo "请设置您的OpenAI API密钥："
    read -p "API密钥: " OPENAI_API_KEY
    export OPENAI_API_KEY
    echo
fi

echo "📦 安装Python依赖..."
pip3 install -r requirements_enhanced.txt
if [ $? -ne 0 ]; then
    echo "❌ Python依赖安装失败"
    exit 1
fi

echo
echo "🚀 启动后端服务..."
python3 web_server.py &
BACKEND_PID=$!

# 等待后端启动
echo "等待后端服务启动..."
sleep 5

echo
echo "📦 检查前端依赖..."
cd frontend
if [ ! -d "node_modules" ]; then
    echo "安装前端依赖..."
    npm install
    if [ $? -ne 0 ]; then
        echo "❌ 前端依赖安装失败"
        exit 1
    fi
fi

echo
echo "🌐 启动前端服务..."
npm run dev &
FRONTEND_PID=$!

cd ..

echo
echo "========================================"
echo "           系统启动完成！"
echo "========================================"
echo
echo "📍 访问地址："
echo "   前端界面: http://localhost:3000"
echo "   后端API:  http://127.0.0.1:8000"
echo "   API文档:  http://127.0.0.1:8000/docs"
echo
echo "💡 使用提示："
echo "   - 前端界面提供完整的用户交互功能"
echo "   - 后端API提供数据服务"
echo "   - 使用 Ctrl+C 停止服务"
echo
echo "📚 更多信息请查看："
echo "   - FRONTEND_GUIDE.md (前端使用指南)"
echo "   - MEDIUM_PRIORITY_GUIDE.md (功能说明)"
echo

# 等待用户中断
wait $BACKEND_PID $FRONTEND_PID