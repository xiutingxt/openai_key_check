import { 
  Title, 
  Text, 
  Stack,
  Card,
  TextInput,
  Button,
  Group,
  Badge,
  Alert,
  LoadingOverlay
} from '@mantine/core'
import { 
  IconCheck, 
  IconX, 
  IconAlertTriangle,
  IconRefresh,
  IconApi
} from '@tabler/icons-react'
import { useState } from 'react'
import { notifications } from '@mantine/notifications'
import { apiService } from '../services/api'

interface FunctionCheckResult {
  model: string
  status: 'success' | 'failed'
  message: string
  error?: string
}

export default function ModelFunctionCheck() {
  const [model, setModel] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [result, setResult] = useState<FunctionCheckResult | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  const checkModelFunctions = async () => {
    if (!model.trim()) {
      notifications.show({
        title: '错误',
        message: '请输入模型名称',
        color: 'red',
      })
      return
    }

    if (!apiKey.trim()) {
      notifications.show({
        title: '错误',
        message: '请输入API密钥',
        color: 'red',
      })
      return
    }

    setIsLoading(true)
    setResult(null)
    
    try {
      const response = await apiService.checkModelFunctions({
        model: model.trim(),
        api_key: apiKey.trim()
      })
      
      setResult({
        model: model.trim(),
        status: 'success',
        message: response.data.message
      })
      
      notifications.show({
        title: '检查完成',
        message: `模型 ${model} 功能检查已完成`,
        color: 'green',
      })
    } catch (error: any) {
      setResult({
        model: model.trim(),
        status: 'failed',
        message: '检查失败',
        error: error.response?.data?.detail || '未知错误'
      })
      
      notifications.show({
        title: '检查失败',
        message: error.response?.data?.detail || '未知错误',
        color: 'red',
      })
    } finally {
      setIsLoading(false)
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'success':
        return <IconCheck size="1rem" color="green" />
      case 'failed':
        return <IconX size="1rem" color="red" />
      default:
        return <IconAlertTriangle size="1rem" color="yellow" />
    }
  }

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'success':
        return <Badge color="green">检查完成</Badge>
      case 'failed':
        return <Badge color="red">检查失败</Badge>
      default:
        return <Badge color="gray">待检查</Badge>
    }
  }

  return (
    <Stack gap="lg">
      <Title order={1}>模型功能检查</Title>

      {/* 输入区域 */}
      <Card withBorder p="lg">
        <Stack gap="md">
          <TextInput
            label="模型名称"
            value={model}
            onChange={(e) => setModel(e.target.value)}
            placeholder="gpt-4o"
            type="text"
            autoComplete="off"
            required
          />

          <TextInput
            label="API密钥"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder="sk-..."
            type="password"
            required
          />

          <Button
            leftSection={<IconApi size="1rem" />}
            onClick={checkModelFunctions}
            loading={isLoading}
            disabled={isLoading}
            w="fit-content"
          >
            检查模型功能
          </Button>
        </Stack>
      </Card>

      {/* 检查结果 */}
      {result && (
        <Card withBorder p="lg">
          <LoadingOverlay visible={isLoading} />
          <Title order={3} mb="md">检查结果</Title>
          
          <Card p="md" withBorder>
            <Group justify="space-between" mb="sm">
              <Group gap="sm">
                {getStatusIcon(result.status)}
                <Text fw={500}>{result.model}</Text>
              </Group>
              {getStatusBadge(result.status)}
            </Group>

            <Text size="sm" c="dimmed" mb="sm">
              {result.message}
            </Text>

            {result.error && (
              <Alert color="red" title="错误信息">
                {result.error}
              </Alert>
            )}
          </Card>
        </Card>
      )}

      {/* 使用说明 */}
      <Alert icon={<IconApi size="1rem" />} title="使用说明" color="blue">
        <Stack gap="xs">
          <Text size="sm">• 检查指定模型是否支持常用功能特性</Text>
          <Text size="sm">• 包括对话能力、代码生成、数学推理等</Text>
          <Text size="sm">• 需要提供有效的API密钥</Text>
          <Text size="sm">• 检查完成后会显示详细的功能支持情况</Text>
        </Stack>
      </Alert>
    </Stack>
  )
}