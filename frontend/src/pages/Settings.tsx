import { 
  Title, 
  Text, 
  Stack,
  Card,
  TextInput,
  NumberInput,
  Switch,
  Button,
  Group,
  Alert
} from '@mantine/core'
import { 
  IconSettings, 
  IconDeviceFloppy,
  IconRefresh,
  IconDatabase,
  IconServer,
  IconShield
} from '@tabler/icons-react'
import { useState, useEffect } from 'react'
import { notifications } from '@mantine/notifications'
import api from '../services/api'

interface AppConfig {
  api: {
    base_url: string
    timeout: number
    retry_count: number
    api_key: string
  }
  cache: {
    memory_max_size: number
    default_ttl: number
    cleanup_interval: number
    enable_db_cache: boolean
  }

  concurrency: {
    max_workers: number
    default_timeout: number
    task_queue_size: number
  }
  web: {
    host: string
    port: number
    debug: boolean
    enable_cors: boolean
  }
}

const defaultConfig: AppConfig = {
  api: {
    base_url: 'https://api.openai.com/v1',
    timeout: 30,
    retry_count: 2,
    api_key: ''
  },
  cache: {
    memory_max_size: 1000,
    default_ttl: 3600,
    cleanup_interval: 300,
    enable_db_cache: true
  },

  concurrency: {
    max_workers: 20,
    default_timeout: 300,
    task_queue_size: 100
  },
  web: {
    host: '127.0.0.1',
    port: 8000,
    debug: false,
    enable_cors: true
  }
}

export default function Settings() {
  const [config, setConfig] = useState<AppConfig>(defaultConfig)
  const [isLoading, setIsLoading] = useState(false)
  const [hasChanges, setHasChanges] = useState(false)

  const loadConfig = async () => {
    setIsLoading(true)
    try {
      const response = await api.get('/config')
      setConfig(response.data)
      notifications.show({
          title: '配置加载成功',
          message: "",
          color: 'green',
      })
    } catch (error: any) {
      notifications.show({
        title: '加载配置失败',
        message: error.response?.data?.detail || '未知错误',
        color: 'red',
      })
    } finally {
      setIsLoading(false)
    }
  }

  const saveConfig = async () => {
    setIsLoading(true)
    try {
      await api.post('/config', config)
      setHasChanges(false)
      notifications.show({
        title: '配置保存成功',
        message: '部分配置需要重启服务后生效',
        color: 'green',
      })
    } catch (error: any) {
      notifications.show({
        title: '保存配置失败',
        message: error.response?.data?.detail || '未知错误',
        color: 'red',
      })
    } finally {
      setIsLoading(false)
    }
  }

  const resetConfig = () => {
    setConfig(defaultConfig)
    setHasChanges(true)
    notifications.show({
        title: '配置已重置',
        message: "",
        color: 'blue',
    })
  }

  const updateConfig = (section: keyof AppConfig, field: string, value: any) => {
    setConfig(prev => ({
      ...prev,
      [section]: {
        ...prev[section],
        [field]: value
      }
    }))
    setHasChanges(true)
  }

  useEffect(() => {
    loadConfig()
  }, [])

  return (
    <Stack gap="lg">
      <Group justify="space-between">
        <Title order={1}>设置</Title>
        <Group>
          <Button
            leftSection={<IconRefresh size="1rem" />}
            onClick={loadConfig}
            loading={isLoading}
            variant="light"
          >
            重新加载
          </Button>
          <Button
            leftSection={<IconDeviceFloppy size="1rem" />}
            onClick={saveConfig}
            loading={isLoading}
            disabled={!hasChanges}
          >
            保存配置
          </Button>
        </Group>
      </Group>

      {/* API配置 */}
      <Card withBorder p="lg">
        <Group gap="sm" mb="md">
          <IconServer size="1.2rem" />
          <Title order={3}>API配置</Title>
        </Group>
        
        <Stack gap="md">
          <TextInput
            label="API基础URL"
            value={config.api.base_url}
            onChange={(e) => updateConfig('api', 'base_url', e.target.value)}
            placeholder="https://api.openai.com/v1"
          />
          
          <TextInput
            label="API密钥"
            value={config.api.api_key}
            onChange={(e) => updateConfig('api', 'api_key', e.target.value)}
            placeholder="sk-..."
            type="password"
            description="全局API密钥，用于模型检查功能"
          />
          
          <Group>
            <NumberInput
              label="超时时间(秒)"
              min={5}
              max={300}
              value={config.api.timeout}
              onChange={(value) => updateConfig('api', 'timeout', Number(value))}
              w={200}
            />
            <NumberInput
              label="重试次数"
              min={0}
              max={5}
              value={config.api.retry_count}
              onChange={(value) => updateConfig('api', 'retry_count', Number(value))}
              w={200}
            />
          </Group>
        </Stack>
      </Card>

      {/* 缓存配置 */}
      <Card withBorder p="lg">
        <Group gap="sm" mb="md">
          <IconDatabase size="1.2rem" />
          <Title order={3}>缓存配置</Title>
        </Group>
        
        <Stack gap="md">
          <Group>
            <NumberInput
              label="内存缓存最大条目数"
              min={100}
              max={10000}
              value={config.cache.memory_max_size}
              onChange={(value) => updateConfig('cache', 'memory_max_size', Number(value))}
              w={250}
            />
            <NumberInput
              label="默认TTL(秒)"
              min={60}
              max={86400}
              value={config.cache.default_ttl}
              onChange={(value) => updateConfig('cache', 'default_ttl', Number(value))}
              w={200}
            />
          </Group>
          
          <Group>
            <NumberInput
              label="清理间隔(秒)"
              min={60}
              max={3600}
              value={config.cache.cleanup_interval}
              onChange={(value) => updateConfig('cache', 'cleanup_interval', Number(value))}
              w={200}
            />
            <Switch
              label="启用数据库缓存"
              checked={config.cache.enable_db_cache}
              onChange={(e) => updateConfig('cache', 'enable_db_cache', e.currentTarget.checked)}
            />
          </Group>
        </Stack>
      </Card>



      {/* 并发配置 */}
      <Card withBorder p="lg">
        <Group gap="sm" mb="md">
          <IconShield size="1.2rem" />
          <Title order={3}>并发配置</Title>
        </Group>
        
        <Stack gap="md">
          <Group>
            <NumberInput
              label="最大工作线程数"
              min={1}
              max={100}
              value={config.concurrency.max_workers}
              onChange={(value) => updateConfig('concurrency', 'max_workers', Number(value))}
              w={200}
            />
            <NumberInput
              label="默认超时时间(秒)"
              min={30}
              max={1800}
              value={config.concurrency.default_timeout}
              onChange={(value) => updateConfig('concurrency', 'default_timeout', Number(value))}
              w={200}
            />
          </Group>
          
          <NumberInput
            label="任务队列大小"
            min={10}
            max={1000}
            value={config.concurrency.task_queue_size}
            onChange={(value) => updateConfig('concurrency', 'task_queue_size', Number(value))}
            w={200}
          />
        </Stack>
      </Card>

      {/* Web配置 */}
      <Card withBorder p="lg">
        <Group gap="sm" mb="md">
          <IconServer size="1.2rem" />
          <Title order={3}>Web服务配置</Title>
        </Group>
        
        <Stack gap="md">
          <Group>
            <TextInput
              label="监听地址"
              value={config.web.host}
              onChange={(e) => updateConfig('web', 'host', e.target.value)}
              w={200}
            />
            <NumberInput
              label="端口"
              min={1000}
              max={65535}
              value={config.web.port}
              onChange={(value) => updateConfig('web', 'port', Number(value))}
              w={150}
            />
          </Group>
          
          <Group>
            <Switch
              label="调试模式"
              checked={config.web.debug}
              onChange={(e) => updateConfig('web', 'debug', e.currentTarget.checked)}
            />
            <Switch
              label="启用CORS"
              checked={config.web.enable_cors}
              onChange={(e) => updateConfig('web', 'enable_cors', e.currentTarget.checked)}
            />
          </Group>
        </Stack>
      </Card>

      {/* 危险操作 */}
      <Card withBorder p="lg" bg="red.0">
        <Title order={3} c="red" mb="md">危险操作</Title>
        
        <Stack gap="md">
          <Alert color="red" title="警告">
            以下操作会影响系统运行，请谨慎操作
          </Alert>
          
          <Group>
            <Button
              color="red"
              variant="outline"
              onClick={resetConfig}
            >
              重置所有配置
            </Button>
          </Group>
        </Stack>
      </Card>

      {/* 配置说明 */}
      <Alert icon={<IconSettings size="1rem" />} title="配置说明" color="blue">
        <Stack gap="xs">
          <Text size="sm">• 修改配置后需要点击"保存配置"按钮</Text>
          <Text size="sm">• 部分配置需要重启服务后才能生效</Text>
          <Text size="sm">• API配置影响所有OpenAI API调用</Text>
          <Text size="sm">• 缓存配置影响内存使用和响应速度</Text>

          <Text size="sm">• 并发配置影响系统处理能力</Text>
          <Text size="sm">• Web配置影响前端访问</Text>
        </Stack>
      </Alert>
    </Stack>
  )
}