# React前端使用指南

## 概述

本项目已升级为使用 **React + Vite + Mantine** 构建的现代化前端界面，提供更好的用户体验和交互性。

## 技术栈

- **React 18** - 现代化用户界面
- **TypeScript** - 类型安全
- **Vite** - 快速构建工具
- **Mantine** - 高质量React组件库
- **React Router** - 单页应用路由
- **Axios** - HTTP客户端
- **Recharts** - 数据可视化
- **Day.js** - 日期处理

## 快速开始

### 1. 环境准备

确保已安装：
- Node.js >= 16.0.0
- npm >= 8.0.0

### 2. 启动后端服务

```bash
# 设置API密钥
set OPENAI_API_KEY=your_api_key

# 启动后端服务
python web_server.py
```

后端将在 http://127.0.0.1:8000 启动

### 3. 启动前端服务

#### Windows用户：
```bash
frontend_start.bat
```

#### Linux/Mac用户：
```bash
chmod +x frontend_start.sh
./frontend_start.sh
```

或手动启动：
```bash
cd frontend
npm install
npm run dev
```

前端将在 http://localhost:3000 启动

### 4. 访问应用

打开浏览器访问 http://localhost:3000

## 功能介绍

### 🎯 仪表板
- **系统概览** - 显示总密钥数、有效/无效密钥统计
- **成功率图表** - 实时显示API调用成功率
- **性能趋势** - 响应时间和成功率趋势图
- **最近检查** - 显示最近的检查记录
- **快速操作** - 快速访问常用功能

### 🔑 密钥检查
- **批量检查** - 支持同时检查多个模型
- **实时状态** - 显示每个模型的检查进度
- **详细结果** - 显示响应时间、Token使用量等信息
- **错误信息** - 详细的错误描述和调试信息
- **统计信息** - 成功率、平均响应时间等统计数据

### 📊 监控中心
- **系统状态** - CPU、内存、磁盘使用率
- **性能指标** - 响应时间、成功率、错误率趋势
- **请求统计** - 请求数量统计图表
- **最近活动** - 系统活动日志
- **数据导出** - 导出监控数据为JSON格式

### ⚙️ 设置管理
- **API配置** - 配置OpenAI API相关设置
- **缓存配置** - 调整缓存策略和大小
- **监控配置** - 配置数据收集和展示
- **并发配置** - 调整并发处理参数
- **Web配置** - 配置Web服务参数

## 界面特性

### 🎨 设计特点
- **现代化UI** - 基于Mantine设计系统
- **响应式布局** - 适配桌面和移动设备
- **暗色主题** - 支持明暗主题切换
- **流畅动画** - 平滑的过渡和微交互

### 📱 响应式设计
- **桌面端** - 完整功能布局
- **平板端** - 自适应布局调整
- **手机端** - 优化的移动体验

### ⚡ 性能优化
- **代码分割** - 按需加载页面组件
- **缓存策略** - 智能数据缓存
- **虚拟化** - 大列表虚拟滚动
- **防抖节流** - 优化用户交互

## API集成

### 代理配置
开发环境下，前端通过Vite代理与后端通信：
```typescript
// vite.config.ts
server: {
  proxy: {
    '/api': {
      target: 'http://127.0.0.1:8000',
      changeOrigin: true,
    },
  },
}
```

### 主要API端点

#### 仪表板
```typescript
GET /api/dashboard
// 返回仪表板统计数据
```

#### 密钥检查
```typescript
POST /api/check
// 启动密钥检查

GET /api/task/{task_id}
// 获取任务状态
```

#### 监控数据
```typescript
GET /api/monitoring/metrics
// 获取性能指标

GET /api/monitoring/status
// 获取系统状态

GET /api/monitoring/activities
// 获取最近活动
```

#### 配置管理
```typescript
GET /api/config
// 获取系统配置

POST /api/config
// 更新系统配置
```

## 开发指南

### 项目结构
```
frontend/
├── src/
│   ├── pages/           # 页面组件
│   │   ├── Dashboard.tsx
│   │   ├── KeyCheck.tsx
│   │   ├── Monitoring.tsx
│   │   └── Settings.tsx
│   ├── services/        # API服务
│   │   └── api.ts
│   ├── utils/           # 工具函数
│   │   └── dayjs.ts
│   ├── App.tsx         # 主应用
│   ├── main.tsx        # 入口文件
│   └── App.css         # 全局样式
├── package.json
├── vite.config.ts
└── tsconfig.json
```

### 组件开发

#### 使用Mantine组件
```tsx
import { Button, Card, Text, Group } from '@mantine/core'

function MyComponent() {
  return (
    <Card p="lg" withBorder>
      <Group justify="space-between">
        <Text>标题</Text>
        <Button variant="filled">按钮</Button>
      </Group>
    </Card>
  )
}
```

#### 数据获取
```tsx
import { useQuery } from '@tanstack/react-query'
import api from '../services/api'

function MyComponent() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['dashboard'],
    queryFn: () => api.get('/dashboard'),
    refetchInterval: 30000, // 30秒刷新
  })

  if (isLoading) return <Text>加载中...</Text>
  if (error) return <Text color="red">加载失败</Text>

  return <div>{JSON.stringify(data)}</div>
}
```

#### 路由导航
```tsx
import { useNavigate } from 'react-router-dom'

function MyComponent() {
  const navigate = useNavigate()

  const handleNavigation = () => {
    navigate('/check')
  }

  return <Button onClick={handleNavigation}>跳转</Button>
}
```

### 样式定制

#### 主题配置
```tsx
import { MantineProvider } from '@mantine/core'

<MantineProvider theme={{
  colorScheme: 'light',
  primaryColor: 'blue',
  fontFamily: 'Inter, sans-serif',
}}>
  <App />
</MantineProvider>
```

#### 自定义样式
```css
/* 自定义动画 */
.animate-spin {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
```

## 部署指南

### 构建生产版本

```bash
cd frontend
npm run build
```

构建文件将输出到 `dist/` 目录

### Nginx配置

```nginx
server {
    listen 80;
    server_name your-domain.com;

    root /path/to/frontend/dist;
    index index.html;

    # 前端路由
    location / {
        try_files $uri $uri/ /index.html;
    }

    # API代理
    location /api {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Docker部署

```dockerfile
# 前端Dockerfile
FROM node:18-alpine as builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

## 故障排除

### 常见问题

1. **前端无法访问后端API**
   - 检查后端服务是否在8000端口运行
   - 确认防火墙设置
   - 检查CORS配置

2. **页面空白或报错**
   - 检查浏览器控制台错误
   - 确认所有依赖已安装
   - 清除浏览器缓存

3. **样式显示异常**
   - 确认Mantine样式已导入
   - 检查CSS模块化配置
   - 验证主题设置

4. **构建失败**
   - 检查TypeScript类型错误
   - 确认所有依赖版本兼容
   - 清除node_modules重新安装

### 调试技巧

1. **浏览器开发者工具**
   - 使用Network面板检查API请求
   - Console面板查看错误信息
   - Elements面板调试样式

2. **React DevTools**
   - 安装浏览器扩展
   - 检查组件状态和props
   - 性能分析

3. **Vite开发服务器**
   - 热重载调试
   - 源码映射
   - 错误堆栈跟踪

## 贡献指南

1. Fork项目
2. 创建功能分支
3. 遵循代码规范
4. 提交Pull Request

### 代码规范
- 使用TypeScript严格模式
- 遵循ESLint规则
- 组件使用函数式写法
- 使用自定义Hooks管理状态

## 更新日志

### v2.0.0 (当前版本)
- ✅ 全新React前端界面
- ✅ 基于Mantine的现代化设计
- ✅ 响应式布局支持
- ✅ 实时数据更新
- ✅ 交互式图表
- ✅ 完整的监控功能

### v1.0.0 (原版本)
- ✅ 基础HTML模板界面
- ✅ 简单的API集成
- ✅ 基本检查功能

---

## 技术支持

如遇问题，请：
1. 查看本文档的故障排除部分
2. 检查GitHub Issues
3. 提交新的Issue描述问题

**享受现代化的前端体验！** 🎉