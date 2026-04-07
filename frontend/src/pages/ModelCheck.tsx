import { 
  Title, 
  Text, 
  Stack,
  Card,
  TextInput,
  Button,
  Group,
  Alert,
  Badge,
  ThemeIcon,
  Select,
} from '@mantine/core'
import { 
  IconCheck, 
  IconX, 
  IconApi
} from '@tabler/icons-react'
import { useState, useEffect } from 'react'
import { notifications } from '@mantine/notifications'
import { apiService } from '../services/api'

interface ModelCheckResult {
  model: string
  status: 'success' | 'failed'
  success_count: number
  total_checks: number
  checks: Array<{
    check_type: string
    status: 'success' | 'failed'
    response_time?: number
    error?: string
  }>
}

export default function ModelCheck() {
  const [model, setModel] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [savedApiKey, setSavedApiKey] = useState('')
  const [results, setResults] = useState<ModelCheckResult[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [checkType, setCheckType] = useState<'single' | 'all'>('single')

  const loadConfig = async () => {
    try {
      const response = await apiService.getConfig()
      const config = response.data
      if (config.api?.api_key) {
        setSavedApiKey(config.api.api_key)
        setApiKey(config.api.api_key)
      }
    } catch (error) {
      console.error('加载配置失败:', error)
    }
  }

  useEffect(() => {
    loadConfig()
  }, [])

  const checkModelAvailability = async () => {
    if (!model.trim()) {
      notifications.show({
        title: '错误',
        message: '请输入模型名称',
        color: 'red',
      })
      return
    }

    const finalApiKey = apiKey.trim() || savedApiKey.trim()
    if (!finalApiKey) {
      notifications.show({
        title: '错误',
        message: '请输入API密钥或在设置中配置',
        color: 'red',
      })
      return
    }

    setIsLoading(true)
    
    try {
      const response = await apiService.checkModels({
        models: [model.trim()],
        api_key: finalApiKey
      })
      
      setResults(response.data.results)
      
      notifications.show({
        title: '检查完成',
        message: `模型 ${model} 检查完成`,
        color: 'green',
      })
    } catch (error: any) {
      notifications.show({
        title: '检查失败',
        message: error.response?.data?.detail || '未知错误',
        color: 'red',
      })
    } finally {
      setIsLoading(false)
    }
  }



  const checkAllModels = async () => {
    const finalApiKey = apiKey.trim() || savedApiKey.trim()
    if (!finalApiKey) {
      notifications.show({
        title: '错误',
        message: '请输入API密钥或在设置中配置',
        color: 'red',
      })
      return
    }

    setIsLoading(true)
    
    try {
      const modelsToCheck = model.trim() ? model.trim().split(',').map(m => m.trim()) : undefined
      
      if (!modelsToCheck || modelsToCheck.length === 0) {
        notifications.show({
          title: '错误',
          message: '请输入要检查的模型列表',
          color: 'red',
        })
        return
      }

      const response = await apiService.checkModels({
        api_key: finalApiKey,
        models: modelsToCheck
      })
      
      setResults(response.data.results)
      
      notifications.show({
        title: '批量检查完成',
        message: `已检查 ${response.data.results.length} 个模型`,
        color: 'green',
      })
    } catch (error: any) {
      notifications.show({
        title: '批量检查失败',
        message: error.response?.data?.detail || '未知错误',
        color: 'red',
      })
    } finally {
      setIsLoading(false)
    }
  }

  const getStatusIcon = (status: 'success' | 'failed') => {
    switch (status) {
      case 'success':
        return <IconCheck size="1rem" color="green" />
      case 'failed':
        return <IconX size="1rem" color="red" />
    }
  }

  const getStatusBadge = (status: 'success' | 'failed') => {
    switch (status) {
      case 'success':
        return <Badge color="green">可用</Badge>
      case 'failed':
        return <Badge color="red">不可用</Badge>
    }
  }

  return (
    <Stack gap="lg">
      <Group justify="space-between">
        <Title order={1}>模型检查</Title>
      </Group>

      {/* 输入区域 */}
      <Card withBorder p="lg">
        <Stack gap="md">
          <Select
            label="检查类型"
            value={checkType}
            onChange={(value) => setCheckType(value as 'single' | 'all')}
            data={[
              { value: 'single', label: '单个模型检查' },
              { value: 'all', label: '批量模型检查' }
            ]}
          />
          
          {checkType === 'single' ? (
            <TextInput
              label="模型名称"
              value={model}
              onChange={(e) => setModel(e.target.value)}
              placeholder="gpt-4o"
              type="text"
              autoComplete="off"
              autoCorrect="off"
              autoCapitalize="off"
              spellCheck="false"
              required
            />
          ) : (
            <TextInput
              label="模型列表（可选）"
              value={model}
              onChange={(e) => setModel(e.target.value)}
              placeholder="gpt-4o,gpt-4,gpt-3.5-turbo（留空检查所有默认模型）"
              description="多个模型用逗号分隔，留空则检查所有默认模型"
              type="text"
              autoComplete="off"
              autoCorrect="off"
              autoCapitalize="off"
              spellCheck="false"
            />
          )}

          <TextInput
            label="API密钥"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder="sk-..."
            type="password"
            description="留空则使用设置中配置的全局API密钥"
          />

          <Group>
            {checkType === 'single' ? (
              <Button
                leftSection={<IconCheck size="1rem" />}
                onClick={checkModelAvailability}
                loading={isLoading}
              >
                检查模型可用性
              </Button>
            ) : (
              <Button
                variant="light"
                leftSection={<IconApi size="1rem" />}
                onClick={checkAllModels}
                loading={isLoading}
              >
                检查指定模型
              </Button>
            )}
          </Group>
        </Stack>
      </Card>

      {/* 检查结果 */}
      {results.length > 0 && (
        <Card withBorder p="lg">
          <Title order={3} mb="md">检查结果</Title>
          <Stack gap="md">
            {results.map((result, index) => (
              <Card key={index} p="md" withBorder>
                <Group justify="space-between" mb="sm">
                  <Group gap="sm">
                    <ThemeIcon variant="light" color={result.status === 'success' ? 'green' : 'red'}>
                      {getStatusIcon(result.status)}
                    </ThemeIcon>
                    <Text fw={500}>{result.model}</Text>
                  </Group>
                  <Group gap="xs">
                    {getStatusBadge(result.status)}
                    <Text size="sm" c="dimmed">
                      {result.success_count}/{result.total_checks} 项检查通过
                    </Text>
                  </Group>
                </Group>

                <Stack gap="xs" mt="sm">
                  <Text size="sm" fw={500}>详细检查结果:</Text>
                  {result.checks.map((check, checkIndex) => (
                    <Group key={checkIndex} justify="space-between">
                      <Text size="sm">{check.check_type}</Text>
                      <Group gap="xs">
                        {getStatusBadge(check.status)}
                        {check.response_time && (
                          <Text size="xs" c="dimmed">{check.response_time}ms</Text>
                        )}
                      </Group>
                    </Group>))}
                </Stack>

                {result.checks.some(check => check.error) && (
                  <Stack gap="xs" mt="sm">
                    <Text size="sm" fw={500} c="red">错误信息:</Text>
                    {result.checks
                      .filter(check => check.error)
                      .map((check, errorIndex) => (
                        <Alert key={errorIndex} color="red" size="xs">
                          {check.check_type}: {check.error}
                        </Alert>
                      ))}
                  </Stack>
                )}
              </Card>
            ))}
          </Stack>
        </Card>
      )}

      {/* 使用说明 */}
      <Alert icon={<IconApi size="1rem" />} title="使用说明" color="blue">
        <Stack gap="xs">
          <Text size="sm">• 单个模型检查：验证指定的模型是否可以使用</Text>
          <Text size="sm">• 批量模型检查：检查多个或所有默认模型的可用性</Text>
          <Text size="sm">• 批量检查时可输入多个模型，用逗号分隔</Text>
          <Text size="sm">• 留空模型列表则检查所有默认模型</Text>
          <Text size="sm">• 请确保API密钥有效且有足够的配额</Text>
        </Stack>
      </Alert>
    </Stack>
  )
}