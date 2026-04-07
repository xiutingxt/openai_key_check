# OpenAI Key Checker Frontend

基于 React + Vite + Mantine 构建的现代化前端界面。

## 技术栈

- **React 18** - 用户界面库
- **TypeScript** - 类型安全的JavaScript
- **Vite** - 快速的构建工具
- **Mantine** - React组件库
- **React Router** - 路由管理
- **Axios** - HTTP客户端
- **Recharts** - 图表库
- **Day.js** - 日期处理

## 功能特性

### 🎯 核心功能
- **仪表板** - 系统概览和统计信息
- **密钥检查** - 批量检查OpenAI API密钥
- **监控中心** - 实时性能监控和系统状态
- **设置管理** - 系统配置管理

### 🎨 界面特性
- **响应式设计** - 支持桌面和移动设备
- **暗色主题** - 支持明暗主题切换
- **实时更新** - 自动刷新数据
- **交互式图表** - 丰富的数据可视化

## 快速开始

### 环境要求
- Node.js >= 16.0.0
- npm >= 8.0.0

### 安装依赖
```bash
npm install
```

### 开发模式
```bash
npm run dev
```

应用将在 http://localhost:3000 启动

### 构建生产版本
```bash
npm run build
```

### 预览生产版本
```bash
npm run preview
```

## 项目结构

```
src/
├── components/          # 通用组件
├── pages/              # 页面组件
│   ├── Dashboard.tsx   # 仪表板
│   ├── KeyCheck.tsx    # 密钥检查
│   ├── Monitoring.tsx  # 监控中心
│   └── Settings.tsx    # 设置页面
├── services/           # API服务
│   └── api.ts         # HTTP客户端配置
├── utils/              # 工具函数
│   └── dayjs.ts       # 日期工具
├── App.tsx            # 主应用组件
├── main.tsx           # 应用入口
└── App.css            # 全局样式
```

## API集成

前端通过代理与后端API通信，开发环境下代理配置在 `vite.config.ts` 中：

```typescript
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

- `GET /api/dashboard` - 获取仪表板数据
- `POST /api/check` - 启动密钥检查
- `GET /api/task/{task_id}` - 查询任务状态
- `GET /api/monitoring/metrics` - 获取性能指标
- `GET /api/config` - 获取系统配置
- `POST /api/config` - 更新系统配置

## 组件使用

### Mantine组件
```tsx
import { Button, Card, Text } from '@mantine/core'

function MyComponent() {
  return (
    <Card p="lg">
      <Text>Hello Mantine!</Text>
      <Button variant="filled">Click me</Button>
    </Card>
  )
}
```

### 图表组件
```tsx
import { LineChart, Line, XAxis, YAxis } from 'recharts'

function MyChart({ data }) {
  return (
    <LineChart data={data}>
      <XAxis dataKey="name" />
      <YAxis />
      <Line type="monotone" dataKey="value" stroke="#8884d8" />
    </LineChart>
  )
}
```

## 状态管理

项目使用React内置状态管理：

- `useState` - 组件本地状态
- `useEffect` - 副作用处理
- `useQuery` (来自@tanstack/react-query) - 服务器状态管理

## 样式指南

### 主题配置
```tsx
import { MantineProvider } from '@mantine/core'

<MantineProvider theme={{
  colorScheme: 'light',
  primaryColor: 'blue',
}}>
  <App />
</MantineProvider>
```

### 自定义样式
- 使用CSS模块化
- 遵循BEM命名规范
- 响应式设计优先

## 开发指南

### 代码规范
- 使用TypeScript严格模式
- 遵循ESLint规则
- 使用Prettier格式化代码

### 提交规范
```bash
feat: 新功能
fix: 修复bug
docs: 文档更新
style: 代码格式调整
refactor: 代码重构
test: 测试相关
chore: 构建工具或辅助工具的变动
```

## 部署

### 环境变量
创建 `.env.production` 文件：
```env
VITE_API_BASE_URL=https://your-api-server.com
VITE_APP_TITLE=OpenAI Key Checker
```

### Docker部署
```dockerfile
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

1. **代理不工作**
   - 检查后端服务是否运行在8000端口
   - 确认vite.config.ts中的代理配置

2. **API请求失败**
   - 检查网络连接
   - 查看浏览器控制台错误信息

3. **样式不生效**
   - 确认Mantine样式已正确导入
   - 检查CSS模块化配置

## 贡献指南

1. Fork项目
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

## 许可证

MIT License