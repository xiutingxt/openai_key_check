@echo off
REM React前端启动脚本 (Windows)

echo 🚀 启动OpenAI Key Checker前端...

REM 检查Node.js
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Node.js未安装，请先安装Node.js
    pause
    exit /b 1
)

REM 检查npm
npm --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ npm未安装，请先安装npm
    pause
    exit /b 1
)

REM 进入前端目录
cd frontend

REM 检查是否已安装依赖
if not exist "node_modules" (
    echo 📦 安装依赖...
    npm install
    if %errorlevel% neq 0 (
        echo ❌ 依赖安装失败
        pause
        exit /b 1
    )
)

REM 启动开发服务器
echo 🌐 启动开发服务器...
npm run dev

pause