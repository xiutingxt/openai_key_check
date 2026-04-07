import { BrowserRouter as Router, Routes, Route, useLocation } from 'react-router-dom'
import { AppShell, Navbar, Header, Text, NavLink, Group, Burger } from '@mantine/core'
import { useDisclosure } from '@mantine/hooks'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { 
  IconKey, 
  IconSettings,
  IconDeviceFloppy,
  IconChecklist,
  IconFunction,
  IconSettingsAutomation,
  IconChartBar
} from '@tabler/icons-react'
import KeyCheck from './pages/KeyCheck'
import ModelCheck from './pages/ModelCheck'
import ModelFunctionCheck from './pages/ModelFunctionCheck'
import ParameterCheck from './pages/ParameterCheck'
import ModelEvaluation from './pages/ModelEvaluation'
import Settings from './pages/Settings'

// 侧边栏导航组件
function NavigationSidebar() {
  const location = useLocation()
  
  const navItems = [
    { href: '/check', label: '密钥检查', icon: <IconKey size="1rem" stroke={1.5} /> },
    { href: '/model-check', label: '模型可用性检查', icon: <IconChecklist size="1rem" stroke={1.5} /> },
    { href: '/model-function', label: '模型功能检查', icon: <IconFunction size="1rem" stroke={1.5} /> },
    { href: '/parameter-check', label: '参数支持检查', icon: <IconSettingsAutomation size="1rem" stroke={1.5} /> },
    { href: '/model-evaluation', label: '模型评测', icon: <IconChartBar size="1rem" stroke={1.5} /> },
    { href: '/settings', label: '设置', icon: <IconSettings size="1rem" stroke={1.5} /> },
  ]

  return (
    <>
      {navItems.map((item) => (
        <NavLink
          key={item.href}
          href={item.href}
          label={item.label}
          leftSection={item.icon}
          active={location.pathname === item.href || (item.href === '/check' && location.pathname === '/')}
          variant="filled"
          style={{
            borderRadius: '8px',
            marginBottom: '4px',
          }}
        />
      ))}
    </>
  )
}

// 创建 QueryClient 实例
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
})

function App() {
  const [opened, { toggle }] = useDisclosure()

  return (
    <QueryClientProvider client={queryClient}>
      <Router future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <AppShell
        navbar={{
          width: 250,
          breakpoint: 'sm',
          collapsed: { mobile: !opened },
        }}
        header={{ height: 60 }}
        padding="md"
      >
        <AppShell.Header>
          <Group h="100%" px="md">
            <Burger opened={opened} onClick={toggle} hiddenFrom="sm" size="sm" />
            <Text size="lg" fw={500}>
              OpenAI API Key Checker
            </Text>
          </Group>
        </AppShell.Header>

        <AppShell.Navbar p="md">
          <NavigationSidebar />
        </AppShell.Navbar>

        <AppShell.Main>
          <Routes>
            <Route path="/" element={<KeyCheck />} />
            <Route path="/check" element={<KeyCheck />} />
            <Route path="/model-check" element={<ModelCheck />} />
            <Route path="/model-function" element={<ModelFunctionCheck />} />
            <Route path="/parameter-check" element={<ParameterCheck />} />
            <Route path="/model-evaluation" element={<ModelEvaluation />} />
            <Route path="/settings" element={<Settings />} />
          </Routes>
        </AppShell.Main>
      </AppShell>
    </Router>
    </QueryClientProvider>
  )
}

export default App