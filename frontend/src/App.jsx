import { useState } from 'react'

import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import SalesAgent from './pages/SalesAgent'
import LeadManagement from './pages/LeadManagement'
import Operations from './pages/Operations'

import DashboardLayout from './layouts/DashboardLayout'
import { clearAccessKey } from './services/api'

export default function App() {

  const [authenticated, setAuthenticated] = useState(false)

  const [activePage, setActivePage] = useState('overview')

  const handleLogin = () => {
    setAuthenticated(true)
    setActivePage('overview')
  }

  const handleLogout = () => {
    clearAccessKey()
    setAuthenticated(false)
    setActivePage('overview')
  }

  const renderPage = () => {

    switch (activePage) {

      case 'overview':
      case 'analytics':
        return <Dashboard />

      case 'agent':
        return <SalesAgent />

      case 'leads':
        return (
          <LeadManagement onNavigate={setActivePage} />
        )

      case 'appointments':
      case 'followups':
      case 'escalations':
      case 'performance':
      case 'reports':
        return (
          <Operations
            key={activePage}
            page={activePage}
          />
        )

      default:
        return <Dashboard />

    }

  }

  if (!authenticated) {
    return <Login onLogin={handleLogin} />
  }

  return (

    <DashboardLayout
      activePage={activePage}
      onNavigate={setActivePage}
      onLogout={handleLogout}
    >

      {renderPage()}

    </DashboardLayout>

  )

}