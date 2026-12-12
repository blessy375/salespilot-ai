import { useState } from 'react'
import {
  Zap,
  LayoutDashboard,
  Bot,
  Users,
  Calendar,
  Mail,
  ShieldAlert,
  BarChart3,
  FileText,
  Activity,
  LogOut,
  Menu,
  X
} from 'lucide-react'

const navigation = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'agent', label: 'AI Sales Agent', icon: Bot },
  { id: 'leads', label: 'Lead Management', icon: Users },
  { id: 'appointments', label: 'Appointments', icon: Calendar },
  { id: 'followups', label: 'Follow-ups', icon: Mail },
  { id: 'escalations', label: 'Escalations', icon: ShieldAlert },
  { id: 'analytics', label: 'Sales Analytics', icon: BarChart3 },
  { id: 'performance', label: 'AI Performance', icon: Activity },
  { id: 'reports', label: 'Management Reports', icon: FileText },
]

export default function DashboardLayout({
  activePage,
  onNavigate,
  onLogout,
  children
}) {
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const currentPage = navigation.find(
    (item) => item.id === activePage
  )

  return (
    <div className="min-h-screen bg-[#080c14] text-slate-200">

      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}

      <aside className={`
        fixed inset-y-0 left-0 z-40 flex w-64 flex-col
        border-r border-white/10 bg-[#0d121e]
        transition-transform duration-300
        ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'}
        lg:translate-x-0
      `}>

        <div className="flex items-center gap-3 border-b border-white/10 p-6">

          <div className="rounded-xl bg-indigo-600 p-2.5 shadow-lg shadow-indigo-600/20">
            <Zap size={24} className="text-white" />
          </div>

          <div>
            <h1 className="text-lg font-bold text-white">
              SalesPilot AI
            </h1>
            <p className="text-[10px] tracking-widest text-slate-500">
              SALES INTELLIGENCE
            </p>
          </div>

          <button
            className="ml-auto lg:hidden"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X size={20} />
          </button>

        </div>

        <div className="px-6 pb-2 pt-8 text-xs font-semibold tracking-widest text-slate-500">
          WORKSPACE
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-3">

          {navigation.map((item) => {
            const Icon = item.icon
            const active = activePage === item.id

            return (
              <button
                key={item.id}
                onClick={() => {
                  onNavigate(item.id)
                  setSidebarOpen(false)
                }}
                className={`
                  flex w-full items-center gap-3 rounded-xl
                  px-4 py-3 text-left text-sm transition-all
                  ${active
                    ? 'bg-indigo-500/15 text-indigo-300'
                    : 'text-slate-400 hover:bg-white/5 hover:text-white'
                  }
                `}
              >
                <Icon size={19} />
                {item.label}
              </button>
            )
          })}

        </nav>

        <div className="border-t border-white/10 p-4">

          <div className="mb-4 rounded-xl border border-indigo-500/15 bg-indigo-500/5 p-4">
            <div className="flex items-center gap-2 text-sm font-medium text-indigo-300">
              <Bot size={17} />
              AI Sales Engine
            </div>

            <p className="mt-2 text-xs text-slate-400">
              Gemini · Autonomous agent
            </p>

            <p className="mt-2 text-xs text-slate-500">
              Demonstration mode
            </p>
          </div>

          <button
            onClick={onLogout}
            className="flex w-full items-center gap-3 rounded-xl px-4 py-3 text-sm text-slate-400 transition hover:bg-red-500/10 hover:text-red-400"
          >
            <LogOut size={19} />
            Logout
          </button>

        </div>

      </aside>

      {/* Main workspace */}

      <main className="min-h-screen lg:ml-64">

        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-white/10 bg-[#080c14]/85 px-6 py-5 backdrop-blur-xl">

          <div className="flex items-center gap-4">

            <button
              className="lg:hidden"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open sidebar"
            >
              <Menu size={24} />
            </button>

            <div>
              <h2 className="text-xl font-semibold text-white">
                {currentPage?.label || 'Overview'}
              </h2>

              <p className="mt-1 text-xs text-slate-500">
                SalesPilot AI / Workspace
              </p>
            </div>

          </div>

          <div className="flex items-center gap-3">

            <span className="hidden rounded-full border border-indigo-500/20 bg-indigo-500/10 px-3 py-1.5 text-xs text-indigo-300 sm:block">
              Demo Mode
            </span>

            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-indigo-600 font-semibold text-white">
              A
            </div>

          </div>

        </header>

        <section className="p-5 md:p-8">
          {children}
        </section>

      </main>

    </div>
  )
}