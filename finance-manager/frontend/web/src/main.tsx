import React from 'react'
import ReactDOM from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ConfigProvider } from 'antd'
import ptBR from 'antd/locale/pt_BR'
import App from './App'
import './styles.css'

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } } })

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ConfigProvider
      locale={ptBR}
      theme={{
        token: {
          colorPrimary: '#1d5a48',
          colorSuccess: '#27805b',
          colorError: '#c85b46',
          colorBgLayout: '#f3f6f4',
          colorText: '#1d2623',
          borderRadius: 4,
          fontFamily: 'Manrope, ui-sans-serif, system-ui, sans-serif',
        },
        components: {
          Layout: { siderBg: '#173f35', headerBg: '#ffffff' },
          Menu: { darkItemBg: '#173f35', darkSubMenuItemBg: '#173f35', darkItemSelectedBg: '#285849' },
        },
      }}
    >
      <QueryClientProvider client={queryClient}><App /></QueryClientProvider>
    </ConfigProvider>
  </React.StrictMode>,
)
