import { useState } from 'react'
import { AppProvider, useApp } from './context/AppContext'
import { Layout } from './components/Layout'
import { OrgOnboarding } from './components/OrgOnboarding'
import { AuthPage } from './pages/AuthPage'
import { DashboardPage } from './pages/DashboardPage'
import { ChatPage } from './pages/ChatPage'
import { ActivityPage } from './pages/ActivityPage'
import { KnowledgeBasePage } from './pages/KnowledgeBasePage'
import { ReportsPage } from './pages/ReportsPage'
import { AdminPage } from './pages/AdminPage'

function AppShell() {
  const { mode, memberships } = useApp()
  const [activePage, setActivePage] = useState('dashboard')

  if (mode === 'auth') {
    return <AuthPage />
  }

  if (mode === 'live' && memberships.length === 0) {
    return <OrgOnboarding standalone />
  }

  return (
    <Layout activePage={activePage} onNavigate={setActivePage}>
      {activePage === 'dashboard' && <DashboardPage onNavigate={setActivePage} />}
      {activePage === 'chat' && <ChatPage />}
      {activePage === 'activity' && <ActivityPage />}
      {activePage === 'knowledge' && <KnowledgeBasePage />}
      {activePage === 'reports' && <ReportsPage />}
      {activePage === 'admin' && <AdminPage />}
    </Layout>
  )
}

export default function App() {
  return (
    <AppProvider>
      <AppShell />
    </AppProvider>
  )
}
