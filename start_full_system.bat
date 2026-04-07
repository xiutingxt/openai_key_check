@echo off
REM 完整系统启动脚本 (后端 + 前端)

echo ========================================
echo    OpenAI Key Checker 完整系统启动
echo ========================================
echo.

REM 检查Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python未安装，请先安装Python
    pause
    exit /b 1
)

REM 检查Node.js
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Node.js未安装，请先安装Node.js
    pause
    exit /b 1
)

echo ✅ 环境检查通过
echo.

REM 设置API密钥（如果未设置）
if "%OPENAI_API_KEY%"=="" (
    echo ⚠️  未设置OPENAI_API_KEY环境变量
    echo 请设置您的OpenAI API密钥：
    set /p OPENAI_API_KEY="API密钥: "
    echo.
)

echo 📦 安装Python依赖...
pip install -r requirements_enhanced.txt
if %errorlevel% neq 0 (
    echo ❌ Python依赖安装失败
    pause
    exit /b 1
)

echo.
echo 🚀 启动后端服务...
start "后端服务" cmd /k "python web_server.py"

REM 等待后端启动
echo 等待后端服务启动...
timeout /t 5 /nobreak >nul

echo.
echo 📦 检查前端依赖...
cd frontend
if not exist "node_modules" (
    echo 安装前端依赖...
    npm install
    if %errorlevel% neq 0 (
        echo ❌ 前端依赖安装失败
        pause
        exit /b 1
    )
)

echo.
echo 🌐 启动前端服务...
start "前端服务" cmd /k "npm run dev"

cd ..

echo.
echo ========================================
echo           系统启动完成！
echo ========================================
echo.
echo 📍 访问地址：
echo    前端界面: http://localhost:3000
echo    后端API:  http://127.0.0.1:8000
echo    API文档:  http://127.0.0.1:8000/docs
echo.
echo 💡 使用提示：
echo    - 前端界面提供完整的用户交互功能
echo    - 后端API提供数据服务
echo    - 关闭命令窗口即可停止对应服务
echo.
echo 📚 更多信息请查看：
echo    - FRONTEND_GUIDE.md (前端使用指南)
echo    - MEDIUM_PRIORITY_GUIDE.md (功能说明)
echo.

pause