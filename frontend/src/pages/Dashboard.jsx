import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import {
  Users,
  UserCheck,
  Target,
  Calendar,
  Mail,
  Activity,
  DollarSign,
  Clock,
  RefreshCw,
  LoaderCircle,
  AlertCircle,
  Bot,
  ArrowUpRight
} from 'lucide-react'

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell
} from 'recharts'

import { getAnalytics } from '../services/api'

const COLORS = [
  '#F9AFAF',
  '#A7C4D9',
  '#F8E5D8',
  '#4B79A1',
  '#8FB8A6',
  '#D88D91',
  '#7898B3',
  '#6FADA7'
]

function StatCard({ title, value, icon: Icon, color, description }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ y: -3 }}
      className="rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5 backdrop-blur-xl transition-colors hover:border-pink-500/30"
    >
      <div className="flex items-center justify-between">
        <div
          className="rounded-xl p-3"
          style={{
            backgroundColor: `${color}18`,
            color
          }}
        >
          <Icon size={22} />
        </div>

        <ArrowUpRight
          size={17}
          className="text-slate-600"
        />
      </div>

      <p className="mt-5 text-sm text-slate-400">
        {title}
      </p>

      <h3 className="mt-2 text-3xl font-bold text-white">
        {value}
      </h3>

      <p className="mt-2 text-xs text-slate-500">
        {description}
      </p>
    </motion.div>
  )
}

function ChartCard({ title, description, children }) {
  return (
    <div className="min-w-0 rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-6">
      <h3 className="text-lg font-semibold text-white">
        {title}
      </h3>

      <p className="mb-6 mt-1 text-sm text-slate-500">
        {description}
      </p>

      {children}
    </div>
  )
}

const tooltipStyle = {
  backgroundColor: 'rgba(11, 22, 40, 0.96)',
  border: '1px solid rgba(167, 196, 217, 0.20)',
  borderRadius: '12px',
  color: '#F8E5D8'
}

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [includeTest, setIncludeTest] = useState(true)

  async function loadDashboard() {
    setLoading(true)
    setError('')

    try {
      const result = await getAnalytics(includeTest)
      setData(result)
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Unable to load dashboard analytics.'
      )
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadDashboard()
  }, [includeTest])

  if (loading) {
    return (
      <div className="flex min-h-[60vh] flex-col items-center justify-center">
        <LoaderCircle
          size={40}
          className="animate-spin text-pink-400"
        />

        <p className="mt-4 text-slate-400">
          Loading sales intelligence...
        </p>
      </div>
    )
  }

  if (error || !data) {
    return (
      <div className="rounded-2xl border border-red-500/20 bg-red-500/5 p-8">
        <AlertCircle
          size={32}
          className="text-red-400"
        />

        <h2 className="mt-4 text-xl font-semibold text-white">
          Dashboard unavailable
        </h2>

        <p className="mt-2 text-slate-400">
          {String(error || 'No analytics available.')}
        </p>

        <button
          onClick={loadDashboard}
          className="mt-5 rounded-xl bg-pink-600 px-5 py-3 text-white"
        >
          Try again
        </button>
      </div>
    )
  }

  const funnel = data.sales_funnel || {}
  const appointments = data.appointments || {}
  const followups = data.follow_ups || {}
  const performance = data.ai_performance || {}
  const economics = data.unit_economics || {}
  const insights = data.customer_insights || {}

  const statusData = Object.entries(
    funnel.status_distribution || {}
  ).map(([name, value]) => ({
    name: name.replaceAll('_', ' '),
    value
  }))

  const followupData = [
    { name: 'Pending', value: followups.pending || 0 },
    { name: 'Sent', value: followups.sent || 0 },
    { name: 'Cancelled', value: followups.cancelled || 0 },
    { name: 'Failed', value: followups.failed || 0 }
  ]

  const intentData = Object.entries(
    insights.lead_intents || {}
  ).map(([name, value]) => ({
    name: name.replaceAll('_', ' '),
    value
  }))

  const cards = [
    {
      title: 'Total Leads',
      value: funnel.total_leads || 0,
      icon: Users,
      color: '#F9AFAF',
      description: 'All recorded leads'
    },
    {
      title: 'Qualified Leads',
      value: funnel.qualified_leads || 0,
      icon: UserCheck,
      color: '#A7C4D9',
      description: 'Lead score of 70 or above'
    },
    {
      title: 'Converted Leads',
      value: funnel.converted_leads || 0,
      icon: Target,
      color: '#8FB8A6',
      description: 'Consultation conversions'
    },
    {
      title: 'Conversion Rate',
      value: `${Number(funnel.conversion_rate || 0).toFixed(1)}%`,
      icon: Activity,
      color: '#4B79A1',
      description: 'Converted leads / total leads'
    },
    {
      title: 'Appointments',
      value: appointments.confirmed || 0,
      icon: Calendar,
      color: '#F8E5D8',
      description: 'Confirmed consultations'
    },
    {
      title: 'Follow-ups Sent',
      value: followups.sent || 0,
      icon: Mail,
      color: '#6FADA7',
      description: 'Email provider accepted'
    },
    {
      title: 'Average AI Latency',
      value: `${(Number(performance.average_latency_ms || 0) / 1000).toFixed(2)}s`,
      icon: Clock,
      color: '#A7C4D9',
      description: 'Logged AI response time'
    },
    {
      title: 'Estimated AI Cost',
      value: `$${Number(economics.known_estimated_cost_usd || 0).toFixed(5)}`,
      icon: DollarSign,
      color: '#8FB8A6',
      description: 'Known logged model costs'
    }
  ]

  return (
    <div className="space-y-8">

      {/* Header */}

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-pink-400">
            SALES INTELLIGENCE
          </p>

          <h1 className="mt-2 text-3xl font-bold tracking-tight text-white">
            Business Overview
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Monitor your autonomous sales operations.
          </p>
        </div>

        <button
          onClick={loadDashboard}
          className="flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-slate-300 transition hover:bg-white/10"
        >
          <RefreshCw size={16} />
          Refresh data
        </button>
      </div>

      {/* Data mode */}

      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-pink-500/20 bg-pink-500/5 p-4">
        <div className="flex items-center gap-3">
          <Bot size={22} className="text-pink-400" />

          <div>
            <p className="text-sm font-semibold text-pink-300">
              Demonstration Workspace
            </p>

            <p className="mt-1 text-xs text-slate-400">
              {includeTest
                ? 'Analytics include synthetic test records.'
                : 'Synthetic test records are excluded.'}
            </p>
          </div>
        </div>

        <label className="flex items-center gap-2 text-sm text-slate-300">
          <input
            type="checkbox"
            checked={includeTest}
            onChange={(e) => setIncludeTest(e.target.checked)}
            className="accent-pink-500"
          />
          Include test data
        </label>
      </div>

      {/* KPI cards */}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((card) => (
          <StatCard key={card.title} {...card} />
        ))}
      </div>

      {/* Lead and follow-up charts */}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">

        <ChartCard
          title="Lead Status Distribution"
          description="Current customer lifecycle stages"
        >
          {statusData.some((item) => item.value > 0) ? (
            <>
              <ResponsiveContainer width="100%" height={260}>
                <PieChart>
                  <Pie
                    data={statusData}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={65}
                    outerRadius={100}
                    paddingAngle={4}
                    stroke="none"
                  >
                    {statusData.map((item, index) => (
                      <Cell
                        key={item.name}
                        fill={COLORS[index % COLORS.length]}
                      />
                    ))}
                  </Pie>

                  <Tooltip contentStyle={tooltipStyle} />
                </PieChart>
              </ResponsiveContainer>

              <div className="grid grid-cols-2 gap-3">
                {statusData.map((item, index) => (
                  <div
                    key={item.name}
                    className="flex items-center gap-2 text-sm"
                  >
                    <span
                      className="h-2.5 w-2.5 rounded-full"
                      style={{
                        backgroundColor:
                          COLORS[index % COLORS.length]
                      }}
                    />

                    <span className="capitalize text-slate-400">
                      {item.name}
                    </span>

                    <span className="ml-auto text-white">
                      {item.value}
                    </span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <p className="py-20 text-center text-slate-500">
              No lead data available.
            </p>
          )}
        </ChartCard>

        <ChartCard
          title="Follow-up Operations"
          description="Automated communication activity"
        >
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={followupData}>
              <CartesianGrid
                stroke="rgba(167, 196, 217, 0.12)"
                strokeDasharray="3 3"
                vertical={false}
              />

              <XAxis
                dataKey="name"
                stroke="#A7C4D9"
                fontSize={12}
                tickLine={false}
                axisLine={false}
              />

              <YAxis
                stroke="#A7C4D9"
                allowDecimals={false}
                tickLine={false}
                axisLine={false}
              />

              <Tooltip
                contentStyle={tooltipStyle}
                cursor={{ fill: 'rgba(167, 196, 217, 0.08)' }}
              />

              <Bar
                dataKey="value"
                name="Follow-ups"
                radius={[6, 6, 0, 0]}
                maxBarSize={55}
              >
                {followupData.map((item, index) => (
                  <Cell
                    key={item.name}
                    fill={[
                      '#F9AFAF',
                      '#8FB8A6',
                      '#A7C4D9',
                      '#D88D91'
                    ][index]}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

      </div>

      {/* Intelligence and performance */}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">

        <ChartCard
          title="Customer Intent"
          description="AI-extracted customer interest levels"
        >
          {intentData.length > 0 ? (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={intentData}>
                <CartesianGrid
                  stroke="rgba(167, 196, 217, 0.12)"
                  strokeDasharray="3 3"
                  vertical={false}
                />

                <XAxis
                  dataKey="name"
                  stroke="#A7C4D9"
                  fontSize={12}
                />

                <YAxis
                  stroke="#A7C4D9"
                  allowDecimals={false}
                />

                <Tooltip contentStyle={tooltipStyle} />

                <Bar
                  dataKey="value"
                  name="Customers"
                  fill="#F9AFAF"
                  radius={[6, 6, 0, 0]}
                  maxBarSize={50}
                />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="py-20 text-center text-sm text-slate-500">
              Customer intent data will appear after conversations.
            </p>
          )}
        </ChartCard>

        <ChartCard
          title="AI Engine Performance"
          description="Logged model and tool execution metrics"
        >
          <div className="space-y-5">
            {[
              ['Total AI requests', performance.total_requests || 0],
              ['Successful requests', performance.successful_requests || 0],
              ['Failed requests', performance.failed_requests || 0],
              ['Total tool executions', performance.total_tool_executions || 0],
              ['Successful tools', performance.successful_tools || 0],
              ['Failed tools', performance.failed_tools || 0],
              ['Total tokens', Number(performance.total_tokens || 0).toLocaleString()],
              ['Requests with unknown cost', economics.requests_with_unknown_cost || 0]
            ].map(([label, value]) => (
              <div
                key={label}
                className="flex items-center justify-between border-b border-white/5 pb-3"
              >
                <span className="text-sm text-slate-400">
                  {label}
                </span>

                <span className="font-semibold text-white">
                  {value}
                </span>
              </div>
            ))}
          </div>
        </ChartCard>

      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-white/10 pt-5 text-xs text-slate-500">
        <span>
          SalesPilot AI · Powered by Gemini and Supabase
        </span>

        <span>
          Last updated: {
            data.generated_at
              ? new Date(data.generated_at).toLocaleString()
              : 'Unavailable'
          }
        </span>
      </div>

    </div>
  )
}