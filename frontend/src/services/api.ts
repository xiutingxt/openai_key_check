import axios from 'axios'

const api = axios.create({
  baseURL: 'http://127.0.0.1:8000/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    // 可以在这里添加认证token等
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
api.interceptors.response.use(
  (response) => {
    return response
  },
  (error) => {
    console.error('API Error:', error)
    
    if (error.response?.status === 401) {
      // 处理认证错误
      window.location.href = '/login'
    }
    
    return Promise.reject(error)
  }
)

// API接口方法
export const apiService = {
  // 1. 密钥检查
  checkKeys: (data: any) => api.post('/check-keys', data),
  
  // 2. 模型可用性检查
  checkModels: (data: any) => api.post('/check-models', data),
  
  // 3. 模型功能检查
  checkModelFunctions: (data: any) => api.post('/check-model-functions', data),
  
  // 4. 参数支持检查
  checkParameters: (data: any) => api.post('/check-parameters', data),
  
  // 5. 模型评测
  evaluateModel: (data: any) => api.post('/evaluate-model', data),
  
  // 配置管理
  getConfig: () => api.get('/config'),
  updateConfig: (data: any) => api.post('/config', data),
}

export default api