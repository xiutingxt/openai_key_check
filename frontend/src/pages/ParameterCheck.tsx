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
  LoadingOverlay,
  Table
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

interface ParameterCheckResult {
  model: string
  status: 'success' | 'failed'
  parameters: {
    temperature: boolean
    max_tokens: boolean
    top_p: boolean
    frequency_penalty: boolean
    presence_penalty: boolean
    stream: boolean
    stop: boolean
  }
  error?: string
}

export default function ParameterCheck() {
  const [model, setModel] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [result, setResult] = useState<ParameterCheckResult | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  const checkParameters = async () => {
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
      const response = await apiService.checkParameters({
        model: model.trim(),
        api_key: apiKey.trim()
      })
      
      setResult(response.data)
      
      notifications.show({
        title: '检查完成',
        message: `模型 ${model} 参数检查已完成`,
        color: 'green',
      })
    } catch (error: any) {
      setResult({
        model: model.trim(),
        status: 'failed',
        parameters: {
          temperature: false,
          max_tokens: false,
          top_p: false,
          frequency_penalty: false,
          presence_penalty: false,
          stream: false,
          stop: false
        },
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

  const getStatusIcon = (status: boolean) => {
    return status ? 
      <IconCheck size="1rem" color="green" /> : 
      <IconX size="1rem" color="red" />
  }

  const getStatusBadge = (status: boolean) => {
    return status ? 
      <Badge color="green">支持</Badge> : 
      <Badge color="red">不支持</Badge>
  }

  const parameterNames = {
    temperature: '温度参数',
    max_tokens: '最大Token数',
    top_p: 'Top P采样',
    frequency_penalty: '频率惩罚',
    presence_penalty: '存在惩罚',
    stream: '流式输出',
    stop: '停止序列'
  }

  return (
    <Stack gap="lg">
      <Title order={1}>参数支持检查</Title>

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
            onClick={checkParameters}
            loading={isLoading}
            disabled={isLoading}
            w="fit-content"
          >
            检查参数支持
          </Button>
        </Stack>
      </Card>

      {/* 检查结果 */}
      {result && (
        <Card withBorder p="lg">
          <LoadingOverlay visible={isLoading} />
          <Title order={3} mb="md">参数支持检查结果</Title>
          
          <Card p="md" withBorder>
            <Group justify="space-between" mb="md">
              <Group gap="sm">
                {result.status === 'success' ? 
                  <IconCheck size="1rem" color="green" /> : 
                  <IconX size="1rem" color="red" />}
                <Text fw={500}>{result.model}</Text>
              </Group>
              <Badge color={result.status === 'success' ? 'green' : 'red'}>
                {result.status === 'success' ? '检查完成' : '检查失败'}
              </Badge>
            </Group>

            {result.error ? (
              <Alert color="red" title="错误信息">
                {result.error}
              </Alert>
            ) : (
              <Table striped highlightOnHover>
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th>参数名称</Table.Th>
                    <Table.Th>支持状态</Table.Th>
                    <Table.Th>图标</Table.Th>
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {Object.entries(result.parameters).map(([param, supported]) => (
                    <Table.Tr key={param}>
                      <Table.Td>
                        <Text fw={500}>{(parameterNames as any)[param] || param}</Text>
                      </Table.Td>
                      <Table.Td>{getStatusBadge(supported)}</Table.Td>
                      <Table.Td>{getStatusIcon(supported)}</Table.Td>
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            )}
          </Card>
        </Card>
      )}

      {/* 使用说明 */}
      <Alert icon={<IconApi size="1rem" />} title="使用说明" color="blue">
        <Stack gap="xs">
          <Text size="sm">• 检查指定模型是否支持常用的Chat/Responses参数</Text>
          <Text size="sm">• 包括温度、最大Token数、Top P采样等参数</Text>
          <Text size="sm">• 需要提供有效的API密钥</Text>
          <Text size="sm">• 检查完成后会显示详细的参数支持情况</Text>
        </Stack>
      </Alert>
    </Stack>
  )
}