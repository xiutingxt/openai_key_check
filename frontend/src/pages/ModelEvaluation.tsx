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
  NumberInput,
  Textarea,
  Progress,
  Table
} from '@mantine/core'
import { 
  IconCheck, 
  IconX, 
  IconAlertTriangle,
  IconRefresh,
  IconApi,
  IconChartBar
} from '@tabler/icons-react'
import { useState } from 'react'
import { notifications } from '@mantine/notifications'
import { apiService } from '../services/api'

interface EvaluationResult {
  model: string
  status: 'success' | 'failed' | 'running'
  progress: number
  metrics?: {
    accuracy: number
    response_time: number
    cost: number
    quality_score: number
  }
  error?: string
  details?: any
}

export default function ModelEvaluation() {
  const [model, setModel] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [budget, setBudget] = useState(0.1)
  const [dataset, setDataset] = useState('')
  const [result, setResult] = useState<EvaluationResult | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  const evaluateModel = async () => {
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

    if (budget <= 0) {
      notifications.show({
        title: '错误',
        message: '预算必须大于0',
        color: 'red',
      })
      return
    }

    setIsLoading(true)
    setResult(null)
    
    try {
      const response = await apiService.evaluateModel({
        model: model.trim(),
        api_key: apiKey.trim(),
        budget,
        dataset: dataset.trim() || undefined
      })
      
      setResult(response.data)
      
      notifications.show({
        title: '评测完成',
        message: `模型 ${model} 评测已完成`,
        color: 'green',
      })
    } catch (error: any) {
      setResult({
        model: model.trim(),
        status: 'failed',
        progress: 0,
        error: error.response?.data?.detail || '未知错误'
      })
      
      notifications.show({
        title: '评测失败',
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
      case 'running':
        return <IconRefresh size="1rem" color="blue" />
      default:
        return <IconAlertTriangle size="1rem" color="yellow" />
    }
  }

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'success':
        return <Badge color="green">评测完成</Badge>
      case 'failed':
        return <Badge color="red">评测失败</Badge>
      case 'running':
        return <Badge color="blue">评测中</Badge>
      default:
        return <Badge color="gray">待评测</Badge>
    }
  }

  return (
    <Stack gap="lg">
      <Title order={1}>模型评测</Title>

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

          <Group>
            <NumberInput
              label="评测预算(美元)"
              value={budget}
              onChange={(value) => setBudget(Number(value))}
              min={0.01}
              max={100}
              step={0.01}
              precision={2}
              w={200}
              required
            />
          </Group>

          <Textarea
            label="评测数据集(可选)"
            value={dataset}
            onChange={(e) => setDataset(e.target.value)}
            placeholder="输入自定义评测数据集，留空使用默认数据集"
            minRows={3}
            maxRows={6}
            autosize
          />

          <Button
            leftSection={<IconChartBar size="1rem" />}
            onClick={evaluateModel}
            loading={isLoading}
            disabled={isLoading}
            w="fit-content"
          >
            开始评测
          </Button>
        </Stack>
      </Card>

      {/* 评测结果 */}
      {result && (
        <Card withBorder p="lg">
          <LoadingOverlay visible={isLoading} />
          <Title order={3} mb="md">评测结果</Title>
          
          <Card p="md" withBorder>
            <Group justify="space-between" mb="md">
              <Group gap="sm">
                {getStatusIcon(result.status)}
                <Text fw={500}>{result.model}</Text>
              </Group>
              {getStatusBadge(result.status)}
            </Group>

            {result.status === 'running' && (
              <Stack gap="sm">
                <Group justify="space-between">
                  <Text fw={500}>评测进度</Text>
                  <Text size="sm">{Math.round(result.progress)}%</Text>
                </Group>
                <Progress value={result.progress} color="blue" />
              </Stack>
            )}

            {result.error ? (
              <Alert color="red" title="错误信息">
                {result.error}
              </Alert>
            ) : result.metrics ? (
              <Stack gap="md">
                <Table striped highlightOnHover>
                  <Table.Thead>
                    <Table.Tr>
                      <Table.Th>指标</Table.Th>
                      <Table.Th>数值</Table.Th>
                      <Table.Th>评分</Table.Th>
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    <Table.Tr>
                      <Table.Td>准确率</Table.Td>
                      <Table.Td>{(result.metrics.accuracy * 100).toFixed(1)}%</Table.Td>
                      <Table.Td>
                        <Badge color={result.metrics.accuracy > 0.8 ? 'green' : result.metrics.accuracy > 0.6 ? 'yellow' : 'red'}>
                          {result.metrics.accuracy > 0.8 ? '优秀' : result.metrics.accuracy > 0.6 ? '良好' : '一般'}
                        </Badge>
                      </Table.Td>
                    </Table.Tr>
                    <Table.Tr>
                      <Table.Td>响应时间</Table.Td>
                      <Table.Td>{result.metrics.response_time.toFixed(0)}ms</Table.Td>
                      <Table.Td>
                        <Badge color={result.metrics.response_time < 1000 ? 'green' : result.metrics.response_time < 3000 ? 'yellow' : 'red'}>
                          {result.metrics.response_time < 1000 ? '快速' : result.metrics.response_time < 3000 ? '中等' : '较慢'}
                        </Badge>
                      </Table.Td>
                    </Table.Tr>
                    <Table.Tr>
                      <Table.Td>成本</Table.Td>
                      <Table.Td>${result.metrics.cost.toFixed(4)}</Table.Td>
                      <Table.Td>
                        <Badge color={result.metrics.cost < budget * 0.5 ? 'green' : 'blue'}>
                          预算内
                        </Badge>
                      </Table.Td>
                    </Table.Tr>
                    <Table.Tr>
                      <Table.Td>质量评分</Table.Td>
                      <Table.Td>{result.metrics.quality_score.toFixed(2)}</Table.Td>
                      <Table.Td>
                        <Badge color={result.metrics.quality_score > 8 ? 'green' : result.metrics.quality_score > 6 ? 'yellow' : 'red'}>
                          {result.metrics.quality_score > 8 ? '高质量' : result.metrics.quality_score > 6 ? '中等' : '一般'}
                        </Badge>
                      </Table.Td>
                    </Table.Tr>
                  </Table.Tbody>
                </Table>
              </Stack>
            ) : null}
          </Card>
        </Card>
      )}

      {/* 使用说明 */}
      <Alert icon={<IconChartBar size="1rem" />} title="使用说明" color="blue">
        <Stack gap="xs">
          <Text size="sm">• 给定预算和数据集对模型进行综合评测</Text>
          <Text size="sm">• 评测指标包括准确率、响应时间、成本和质量评分</Text>
          <Text size="sm">• 需要提供有效的API密钥和合理的预算</Text>
          <Text size="sm">• 可以输入自定义数据集或使用默认数据集</Text>
          <Text size="sm">• 评测完成后会显示详细的性能指标</Text>
        </Stack>
      </Alert>
    </Stack>
  )
}