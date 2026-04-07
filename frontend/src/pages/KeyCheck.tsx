import { 
  Title, 
  Text, 
  Stack,
  Card,
  TextInput,
  Textarea,
  Button,
  Group,
  Badge,
  Progress,
  Table,
  Alert,
  NumberInput
} from '@mantine/core'
import { 
  IconKey, 
  IconCheck,
  IconX,
  IconClock,
  IconAlertTriangle,
  IconRefresh
} from '@tabler/icons-react'
import { useState, useEffect } from 'react'
import { notifications } from '@mantine/notifications'
import { apiService } from '../services/api'

interface KeyCheckRequest {
  models: string[]
  timeout?: number
  retry_count?: number
}

interface KeyCheckResult {
  api_key: string
  model: string
  status: 'success' | 'failed' | 'pending' | 'running'
  response_time?: number
  error?: string
  tokens_used?: number
  model_info?: {
    max_tokens: number
    context_length: number
  }
}

export default function KeyCheck() {
  const [apiKeyInput, setApiKeyInput] = useState('')
  const [model, setModel] = useState('gpt-4.1')
  const [timeout, setTimeout] = useState(30)
  const [retryCount, setRetryCount] = useState(2)
  const [isChecking, setIsChecking] = useState(false)
  const [results, setResults] = useState<KeyCheckResult[]>([])
  const [progress, setProgress] = useState(0)

  const parseApiKeys = (input: string): string[] => {
    return input
      .split('\n')
      .map(key => key.trim())
      .filter(key => key.length > 0)
  }

  const handleBatchCheck = async () => {
    const validApiKeys = parseApiKeys(apiKeyInput)
    
    if (validApiKeys.length === 0) {
      notifications.show({
        title: '错误',
        message: '请至少输入一个API密钥',
        color: 'red',
      })
      return
    }

    if (!model.trim()) {
      notifications.show({
        title: '错误',
        message: '请输入模型名称',
        color: 'red',
      })
      return
    }

    setIsChecking(true)
    setProgress(0)
    setResults([])

    try {
      // 初始化结果状态
      const initialResults: KeyCheckResult[] = validApiKeys.map(apiKey => ({
        api_key: apiKey.slice(0, 8) + '...',
        model,
        status: 'pending'
      }))
      setResults(initialResults)

      // 发起检查请求 - 直接调用新接口
      const response = await apiService.checkKeys({
        api_keys: validApiKeys,
        model: model.trim(),
        timeout
      })

      const { results: checkResults, total, success_count, failed_count } = response.data

      // 更新结果
      setResults(checkResults.map((result: any) => ({
        ...result,
        api_key: result.api_key ? result.api_key.slice(0, 8) + '...' : 'Unknown'
      })))
      setProgress(100)
      setIsChecking(false)

      notifications.show({
        title: '检查完成',
        message: `成功: ${success_count}, 失败: ${failed_count}`,
        color: failed_count === 0 ? 'green' : 'orange',
      })

    } catch (error: any) {
      setIsChecking(false)
      notifications.show({
        title: '检查失败',
        message: error.response?.data?.detail || '未知错误',
        color: 'red',
      })
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'success':
        return <IconCheck size="1rem" color="green" />
      case 'failed':
        return <IconX size="1rem" color="red" />
      case 'running':
        return <IconRefresh size="1rem" color="blue" className="animate-spin" />
      default:
        return <IconClock size="1rem" color="gray" />
    }
  }

  const getStatusBadge = (status: string) => {
    const config = {
      success: { color: 'green', text: '成功' },
      failed: { color: 'red', text: '失败' },
      running: { color: 'blue', text: '运行中' },
      pending: { color: 'gray', text: '等待中' }
    }
    
    const { color, text } = config[status as keyof typeof config] || { color: 'gray', text: status }
    
    return <Badge color={color} variant="light">{text}</Badge>
  }

  return (
    <Stack gap="lg">
      <Title order={1}>密钥检查</Title>

      {/* 配置区域 */}
      <Card withBorder p="lg">
        <Stack gap="md">
          <Title order={3}>检查配置</Title>
          
          <div>
            <Textarea
              label="API密钥"
              placeholder="请输入API密钥，多个密钥请用回车分隔&#10;例如：&#10;sk-xxx1&#10;sk-xxx2&#10;sk-xxx3"
              value={apiKeyInput}
              onChange={(e) => setApiKeyInput(e.target.value)}
              leftSection={<IconKey size="1rem" />}
              minRows={3}
              maxRows={10}
              autosize
              required
            />
          </div>

          <TextInput
            label="模型名称"
            placeholder="gpt-4.1"
            value={model}
            onChange={(e) => setModel(e.target.value)}
            leftSection={<IconKey size="1rem" />}
            required
          />

          <Group>
            <NumberInput
              label="超时时间(秒)"
              min={5}
              max={300}
              value={timeout}
              onChange={(value) => setTimeout(Number(value))}
              w={200}
            />
            <NumberInput
              label="重试次数"
              min={0}
              max={5}
              value={retryCount}
              onChange={(value) => setRetryCount(Number(value))}
              w={200}
            />
          </Group>

          <Button
            leftSection={<IconKey size="1rem" />}
            onClick={handleBatchCheck}
            loading={isChecking}
            disabled={isChecking}
            w="fit-content"
          >
            开始检查
          </Button>
        </Stack>
      </Card>

      {/* 进度显示 */}
      {isChecking && (
        <Card withBorder p="lg">
          <Stack gap="md">
            <Group justify="space-between">
              <Text fw={500}>检查进度</Text>
              <Text size="sm">{Math.round(progress)}%</Text>
            </Group>
            <Progress value={progress} color="blue" />
          </Stack>
        </Card>
      )}

      {/* 结果显示 */}
      {results.length > 0 && (
        <Card withBorder p="lg">
          <Title order={3} mb="md">检查结果</Title>
          
          <Table striped highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>API密钥</Table.Th>
                <Table.Th>模型</Table.Th>
                <Table.Th>状态</Table.Th>
                <Table.Th>响应时间</Table.Th>
                <Table.Th>Token使用</Table.Th>
                <Table.Th>错误信息</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {results.map((result, index) => (
                <Table.Tr key={index}>
                  <Table.Td>
                    <Text size="sm" c="dimmed">{result.api_key}</Text>
                  </Table.Td>
                  <Table.Td>
                    <Group gap="xs">
                      {getStatusIcon(result.status)}
                      <Text fw={500}>{result.model}</Text>
                    </Group>
                  </Table.Td>
                  <Table.Td>{getStatusBadge(result.status)}</Table.Td>
                  <Table.Td>
                    {result.response_time ? `${result.response_time}ms` : '-'}
                  </Table.Td>
                  <Table.Td>
                    {result.tokens_used ? result.tokens_used : '-'}
                  </Table.Td>
                  <Table.Td>
                    {result.error ? (
                      <Text size="sm" c="red">{result.error}</Text>
                    ) : '-'}
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>

          {/* 统计信息 */}
          {results.length > 0 && (
            <Group mt="md" gap="xl">
              <Text size="sm">
                <span style={{ fontWeight: 500 }}>总计:</span> {results.length}
              </Text>
              <Text size="sm" c="green">
                <span style={{ fontWeight: 500 }}>成功:</span> {results.filter(r => r.status === 'success').length}
              </Text>
              <Text size="sm" c="red">
                <span style={{ fontWeight: 500 }}>失败:</span> {results.filter(r => r.status === 'failed').length}
              </Text>
              <Text size="sm" c="blue">
                <span style={{ fontWeight: 500 }}>平均响应时间:</span> {
                  Math.round(
                    results
                      .filter(r => r.response_time)
                      .reduce((sum, r) => sum + (r.response_time || 0), 0) / 
                    results.filter(r => r.response_time).length
                  ) || 0
                }ms
              </Text>
            </Group>
          )}
        </Card>
      )}

      {/* 使用说明 */}
      <Alert icon={<IconAlertTriangle size="1rem" />} title="使用说明" color="blue">
        <Stack gap="xs">
          <Text size="sm">• 在文本框中输入一个或多个OpenAI API密钥</Text>
          <Text size="sm">• 多个密钥请用回车符分隔（每行一个密钥）</Text>
          <Text size="sm">• 输入要检查的模型名称（默认：gpt-4.1）</Text>
          <Text size="sm">• 设置超时时间和重试次数</Text>
          <Text size="sm">• 点击"开始检查"按钮批量检查所有密钥</Text>
          <Text size="sm">• 查看实时检查结果和统计信息</Text>
        </Stack>
      </Alert>
    </Stack>
  )
}