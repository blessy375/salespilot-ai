import { useEffect, useState } from 'react'
import {
  Calendar,
  Mail,
  ShieldAlert,
  Activity,
  FileText,
  RefreshCw,
  LoaderCircle,
  AlertCircle,
  CheckCircle2,
  Clock,
  Zap,
  DollarSign,
  Search,
  X,
  Send,
  ExternalLink,
  Play,
  Bot
} from 'lucide-react'

import {
  getLeads,
  getAppointments,
  getFollowUps,
  processFollowUps,
  getEscalations,
  getAnalytics,
  getLogs,
  getReports,
  generateReport,
  deliverReport
} from '../services/api'

// ==========================================
// MODULE CONFIGURATION
// ==========================================

const modules = {
  appointments: {
    title: 'Appointments',
    category: 'CALENDAR MANAGEMENT',
    description: 'Monitor autonomous consultation bookings.',
    icon: Calendar,
    fetch: getAppointments,
    dataKey: 'appointments'
  },

  followups: {
    title: 'Follow-ups',
    category: 'AUTONOMOUS OUTREACH',
    description: 'Monitor scheduled and processed customer follow-ups.',
    icon: Mail,
    fetch: getFollowUps,
    dataKey: 'follow_ups'
  },

  escalations: {
    title: 'Human Escalations',
    category: 'HUMAN-IN-THE-LOOP',
    description: 'Monitor customer requests requiring human intervention.',
    icon: ShieldAlert,
    fetch: getEscalations,
    dataKey: 'escalations'
  },

  performance: {
    title: 'AI Performance',
    category: 'MODEL OBSERVABILITY',
    description: 'Monitor model execution, latency, tokens and estimated costs.',
    icon: Activity,
    fetch: getLogs,
    dataKey: 'logs'
  },

  reports: {
    title: 'Management Reports',
    category: 'BUSINESS INTELLIGENCE',
    description: 'Generate and review automated management reports.',
    icon: FileText,
    fetch: getReports,
    dataKey: 'reports'
  }
}

// ==========================================
// FORMATTING UTILITIES
// ==========================================

function formatDate(value) {
  if (!value) return 'Not available'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return String(value)

  return date.toLocaleString('en-IN', {
    timeZone: 'Asia/Kolkata',
    dateStyle: 'medium',
    timeStyle: 'short'
  })
}

function formatText(value) {
  return String(value ?? 'Unknown').replaceAll('_', ' ')
}

function formatCost(value) {
  if (value == null) return 'Unknown'

  return `$${Number(value).toFixed(6)}`
}

function StatusBadge({ status }) {
  const value = String(status || 'unknown')

  const colors = {
    confirmed: 'bg-green-500/10 text-green-400',
    completed: 'bg-green-500/10 text-green-400',
    sent: 'bg-green-500/10 text-green-400',
    accepted: 'bg-green-500/10 text-green-400',
    resolved: 'bg-green-500/10 text-green-400',
    success: 'bg-green-500/10 text-green-400',

    pending: 'bg-amber-500/10 text-amber-400',
    processing: 'bg-blue-500/10 text-blue-400',
    in_progress: 'bg-blue-500/10 text-blue-400',
    open: 'bg-amber-500/10 text-amber-400',

    failed: 'bg-red-500/10 text-red-400',
    cancelled: 'bg-slate-500/10 text-slate-400',
    urgent: 'bg-red-500/10 text-red-400',
    high: 'bg-orange-500/10 text-orange-400',
    medium: 'bg-amber-500/10 text-amber-400',
    low: 'bg-blue-500/10 text-blue-400'
  }

  return (
    <span className={`inline-flex rounded-full px-3 py-1 text-xs font-medium capitalize ${
      colors[value] || 'bg-slate-500/10 text-slate-300'
    }`}>
      {formatText(value)}
    </span>
  )
}

// ==========================================
// REUSABLE COMPONENTS
// ==========================================

function MetricCard({
  label,
  value,
  icon: Icon,
  color = 'text-pink-400',
  description
}) {
  return (
    <div className="rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5">

      <Icon size={23} className={color} />

      <p className="mt-4 text-sm text-slate-400">
        {label}
      </p>

      <h2 className="mt-2 break-words text-2xl font-bold text-white">
        {value}
      </h2>

      {description && (
        <p className="mt-2 text-xs text-slate-500">
          {description}
        </p>
      )}
    </div>
  )
}

function DataTable({ columns, records, onSelect }) {
  return (
    <div className="overflow-x-auto">

      <table className="w-full whitespace-nowrap text-left text-sm">

        <thead className="border-b border-white/10 bg-white/[0.02] text-xs uppercase tracking-wide text-slate-500">

          <tr>
            {columns.map(column => (
              <th key={column.label} className="px-5 py-4">
                {column.label}
              </th>
            ))}

            <th className="px-5 py-4">
              Action
            </th>
          </tr>

        </thead>

        <tbody>
          {records.map((record, index) => (
            <tr
              key={record.id || index}
              className="border-b border-white/5 transition hover:bg-white/[0.03]"
            >

              {columns.map(column => (
                <td
                  key={column.label}
                  className="max-w-[300px] truncate px-5 py-5 text-slate-300"
                >
                  {column.render
                    ? column.render(record)
                    : record[column.key] ?? 'Not available'}
                </td>
              ))}

              <td className="px-5 py-5">

                <button
                  onClick={() => onSelect(record)}
                  className="rounded-lg bg-pink-500/10 px-3 py-2 text-xs font-medium text-pink-300 hover:bg-pink-500/20"
                >
                  View Details
                </button>

              </td>

            </tr>
          ))}

          {records.length === 0 && (
            <tr>
              <td
                colSpan={columns.length + 1}
                className="p-12 text-center text-slate-500"
              >
                No matching records available.
              </td>
            </tr>
          )}
        </tbody>

      </table>
    </div>
  )
}

// ==========================================
// MAIN OPERATIONS COMPONENT
// ==========================================

export default function Operations({ page }) {
  const config = modules[page]

  const [records, setRecords] = useState([])
  const [leads, setLeads] = useState({})
  const [analytics, setAnalytics] = useState(null)

  const [loading, setLoading] = useState(true)
  const [actionLoading, setActionLoading] = useState(false)

  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState('all')
  const [selected, setSelected] = useState(null)

  // ==========================================
  // LOAD BACKEND DATA
  // ==========================================

  async function loadData() {
    setLoading(true)
    setError('')

    try {
      const [result, leadResult, analyticsResult] =
        await Promise.all([
          config.fetch(),
          getLeads(),
          page === 'performance'
            ? getAnalytics(true)
            : Promise.resolve(null)
        ])

      const demoLeads = (leadResult.leads || []).filter(
        lead => lead.source === 'test'
      )

      const leadMap = Object.fromEntries(
        demoLeads.map(lead => [lead.id, lead])
      )

      setLeads(leadMap)

      let items = result[config.dataKey] || []

      if (page !== 'reports') {
        items = items.filter(
          item => item.lead_id && leadMap[item.lead_id]
        )
      }

      setRecords(items)
      setAnalytics(analyticsResult)

    } catch (err) {
      setError(
        err.response?.data?.detail
          ? String(err.response.data.detail)
          : 'Unable to retrieve module data.'
      )

    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [page])

  function customerName(leadId) {
    return leads[leadId]?.name || 'Unknown customer'
  }

  function companyName(leadId) {
    return leads[leadId]?.company || 'Unknown company'
  }

  function recordStatus(record) {
    if (page === 'performance') {
      return record.success ? 'success' : 'failed'
    }

    if (page === 'reports') {
      return record.delivery_status || 'pending'
    }

    return record.status || 'unknown'
  }

  const availableStatuses = [
    ...new Set(records.map(recordStatus))
  ]

  const filteredRecords = records.filter(record => {
    const searchable = [
      JSON.stringify(record),
      customerName(record.lead_id),
      companyName(record.lead_id)
    ].join(' ').toLowerCase()

    return (
      searchable.includes(search.toLowerCase().trim()) &&
      (
        filter === 'all' ||
        recordStatus(record) === filter
      )
    )
  })

  // ==========================================
  // EXECUTE MANAGEMENT ACTIONS
  // ==========================================

  async function executeAction(action) {
    setActionLoading(true)
    setNotice('')
    setError('')

    try {
      const result = await action()

      if (result.success === false) {
        throw new Error(
          result.error || 'Action could not be completed.'
        )
      }

      if (action === processFollowUps) {
        setNotice(
          'Due follow-up processing completed. Review individual statuses for results.'
        )

      } else if (action === generateReport) {
        setNotice('Management report generated successfully.')

      } else if (action === deliverReport) {
        setNotice(
          result.status === 'already_accepted'
            ? 'Today’s report was already accepted by the email provider.'
            : result.status === 'accepted'
              ? 'Test report accepted by the email provider.'
              : 'Report delivery request completed. Review its delivery status.'
        )
      }

      await loadData()

    } catch (err) {
      setError(
        err.message || 'Unable to complete the requested action.'
      )

    } finally {
      setActionLoading(false)
    }
  }

  // ==========================================
  // APPOINTMENTS CONFIGURATION
  // ==========================================

  function appointmentMetrics() {
    return [
      {
        label: 'Total Appointments',
        value: records.length,
        icon: Calendar
      },
      {
        label: 'Confirmed',
        value: records.filter(
          item => item.status === 'confirmed'
        ).length,
        icon: CheckCircle2,
        color: 'text-green-400'
      },
      {
        label: 'Pending',
        value: records.filter(
          item => item.status === 'pending'
        ).length,
        icon: Clock,
        color: 'text-amber-400'
      },
      {
        label: 'Failed or Cancelled',
        value: records.filter(
          item => ['failed', 'cancelled'].includes(item.status)
        ).length,
        icon: AlertCircle,
        color: 'text-red-400'
      }
    ]
  }

  function appointmentColumns() {
    return [
      {
        label: 'Customer',
        render: item => customerName(item.lead_id)
      },
      {
        label: 'Company',
        render: item => companyName(item.lead_id)
      },
      {
        label: 'Appointment',
        key: 'title'
      },
      {
        label: 'Scheduled Time (IST)',
        render: item => formatDate(item.scheduled_at)
      },
      {
        label: 'Duration',
        render: item => `${item.duration_minutes || 30} min`
      },
      {
        label: 'Status',
        render: item => <StatusBadge status={item.status} />
      }
    ]
  }

  // ==========================================
  // FOLLOW-UP CONFIGURATION
  // ==========================================

  function followUpMetrics() {
    return [
      {
        label: 'Total Follow-ups',
        value: records.length,
        icon: Mail
      },
      {
        label: 'Pending',
        value: records.filter(
          item => item.status === 'pending'
        ).length,
        icon: Clock,
        color: 'text-amber-400'
      },
      {
        label: 'Provider Accepted',
        value: records.filter(
          item => item.status === 'sent'
        ).length,
        icon: CheckCircle2,
        color: 'text-green-400'
      },
      {
        label: 'Cancelled or Failed',
        value: records.filter(
          item => ['cancelled', 'failed'].includes(item.status)
        ).length,
        icon: AlertCircle,
        color: 'text-red-400'
      }
    ]
  }

  function followUpColumns() {
    return [
      {
        label: 'Customer',
        render: item => customerName(item.lead_id)
      },
      {
        label: 'Reason',
        key: 'reason'
      },
      {
        label: 'Channel',
        key: 'channel'
      },
      {
        label: 'Scheduled Time (IST)',
        render: item => formatDate(item.scheduled_at)
      },
      {
        label: 'Attempts',
        render: item => item.attempt_count || 0
      },
      {
        label: 'Status',
        render: item => <StatusBadge status={item.status} />
      }
    ]
  }

  // ==========================================
  // ESCALATION CONFIGURATION
  // ==========================================

  function escalationMetrics() {
    return [
      {
        label: 'Total Escalations',
        value: records.length,
        icon: ShieldAlert
      },
      {
        label: 'Open Requests',
        value: records.filter(
          item => item.status === 'open'
        ).length,
        icon: Clock,
        color: 'text-amber-400'
      },
      {
        label: 'High Priority Active',
        value: records.filter(
          item =>
            ['high', 'urgent'].includes(item.priority) &&
            item.status !== 'resolved'
        ).length,
        icon: AlertCircle,
        color: 'text-red-400'
      },
      {
        label: 'Resolved',
        value: records.filter(
          item => item.status === 'resolved'
        ).length,
        icon: CheckCircle2,
        color: 'text-green-400'
      }
    ]
  }

  function escalationColumns() {
    return [
      {
        label: 'Customer',
        render: item => customerName(item.lead_id)
      },
      {
        label: 'Company',
        render: item => companyName(item.lead_id)
      },
      {
        label: 'Reason',
        key: 'reason'
      },
      {
        label: 'Priority',
        render: item => <StatusBadge status={item.priority} />
      },
      {
        label: 'Created (IST)',
        render: item => formatDate(item.created_at)
      },
      {
        label: 'Status',
        render: item => <StatusBadge status={item.status} />
      }
    ]
  }

  // ==========================================
  // AI PERFORMANCE CONFIGURATION
  // ==========================================

  function performanceMetrics() {
    const performance = analytics?.ai_performance || {}
    const economics = analytics?.unit_economics || {}

    return [
      {
        label: 'Logged AI Requests',
        value: performance.total_requests ?? 0,
        icon: Bot
      },
      {
        label: 'API Success Rate',
        value: `${Number(performance.success_rate || 0).toFixed(1)}%`,
        icon: CheckCircle2,
        color: 'text-green-400'
      },
      {
        label: 'Average Latency',
        value: `${(
          Number(performance.average_latency_ms || 0) / 1000
        ).toFixed(2)}s`,
        icon: Zap,
        color: 'text-amber-400'
      },
      {
        label: 'Known Estimated Cost',
        value: formatCost(economics.known_estimated_cost_usd),
        icon: DollarSign,
        color: 'text-green-400',
        description: 'Not actual provider billing'
      },
      {
        label: 'Input Tokens',
        value: Number(
          performance.input_tokens || 0
        ).toLocaleString(),
        icon: Activity
      },
      {
        label: 'Output Tokens',
        value: Number(
          performance.output_tokens || 0
        ).toLocaleString(),
        icon: Activity
      },
      {
        label: 'Tool Executions',
        value: performance.total_tool_executions ?? 0,
        icon: Zap
      },
      {
        label: 'Tool Success Rate',
        value: `${Number(
          performance.tool_success_rate || 0
        ).toFixed(1)}%`,
        icon: CheckCircle2,
        color: 'text-green-400'
      }
    ]
  }

  function performanceColumns() {
    return [
      {
        label: 'Model',
        key: 'model'
      },
      {
        label: 'Action',
        render: item => formatText(item.action)
      },
      {
        label: 'Tool',
        render: item => item.tool_name || '—'
      },
      {
        label: 'Latency',
        render: item =>
          item.latency_ms == null
            ? '—'
            : `${Number(item.latency_ms).toFixed(0)} ms`
      },
      {
        label: 'Tokens',
        render: item =>
          Number(item.input_tokens || 0) +
          Number(item.output_tokens || 0)
      },
      {
        label: 'Estimated Cost',
        render: item =>
          item.metadata?.cost_available === false
            ? 'Unknown'
            : formatCost(item.cost_usd)
      },
      {
        label: 'Status',
        render: item => (
          <StatusBadge
            status={item.success ? 'success' : 'failed'}
          />
        )
      }
    ]
  }

  // ==========================================
  // REPORT CONFIGURATION
  // ==========================================

  function reportMetrics() {
    return [
      {
        label: 'Generated Reports',
        value: records.length,
        icon: FileText
      },
      {
        label: 'Provider Accepted',
        value: records.filter(
          item => item.delivery_status === 'accepted'
        ).length,
        icon: CheckCircle2,
        color: 'text-green-400'
      },
      {
        label: 'Pending Delivery',
        value: records.filter(
          item => item.delivery_status === 'pending'
        ).length,
        icon: Clock,
        color: 'text-amber-400'
      },
      {
        label: 'Delivery Failed',
        value: records.filter(
          item => item.delivery_status === 'failed'
        ).length,
        icon: AlertCircle,
        color: 'text-red-400'
      }
    ]
  }

  function reportColumns() {
    return [
      {
        label: 'Report Date',
        key: 'report_date'
      },
      {
        label: 'Total Leads',
        key: 'total_leads'
      },
      {
        label: 'Qualified',
        key: 'qualified_leads'
      },
      {
        label: 'Converted',
        key: 'converted_leads'
      },
      {
        label: 'Conversion Rate',
        render: item =>
          `${Number(item.conversion_rate || 0).toFixed(1)}%`
      },
      {
        label: 'Estimated Cost',
        render: item => formatCost(item.total_cost_usd)
      },
      {
        label: 'Delivery',
        render: item => (
          <StatusBadge status={item.delivery_status} />
        )
      }
    ]
  }

  // ==========================================
  // SELECT MODULE
  // ==========================================

  const metrics = {
    appointments: appointmentMetrics,
    followups: followUpMetrics,
    escalations: escalationMetrics,
    performance: performanceMetrics,
    reports: reportMetrics
  }[page]()

  const columns = {
    appointments: appointmentColumns,
    followups: followUpColumns,
    escalations: escalationColumns,
    performance: performanceColumns,
    reports: reportColumns
  }[page]()

  const PageIcon = config.icon

  // ==========================================
  // RENDER INTERFACE
  // ==========================================

  return (
    <div className="space-y-6">

      {/* Header */}

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <p className="text-sm font-medium text-pink-400">
            {config.category}
          </p>

          <div className="mt-2 flex items-center gap-3">

            <PageIcon
              size={30}
              className="text-pink-400"
            />

            <h1 className="text-3xl font-bold text-white">
              {config.title}
            </h1>

          </div>

          <p className="mt-2 text-sm text-slate-400">
            {config.description}
          </p>

        </div>

        <div className="flex flex-wrap gap-3">

          <button
            onClick={loadData}
            disabled={loading || actionLoading}
            className="flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-slate-300 hover:bg-white/10"
          >
            <RefreshCw
              size={16}
              className={loading ? 'animate-spin' : ''}
            />
            Refresh
          </button>

          {page === 'followups' && (
            <button
              disabled={loading || actionLoading}
              onClick={() => executeAction(processFollowUps)}
              className="flex items-center gap-2 rounded-xl bg-pink-600 px-4 py-3 text-sm font-medium text-white hover:bg-pink-500"
            >
              {actionLoading
                ? <LoaderCircle size={16} className="animate-spin" />
                : <Play size={16} />}

              Process Due Follow-ups
            </button>
          )}

          {page === 'reports' && (
            <>

              <button
                disabled={loading || actionLoading}
                onClick={() => executeAction(generateReport)}
                className="flex items-center gap-2 rounded-xl bg-pink-600 px-4 py-3 text-sm font-medium text-white hover:bg-pink-500"
              >
                <FileText size={16} />
                Generate Report
              </button>

              <button
                disabled={loading || actionLoading}
                onClick={() => executeAction(deliverReport)}
                className="flex items-center gap-2 rounded-xl border border-green-500/20 bg-green-500/10 px-4 py-3 text-sm font-medium text-green-400"
              >
                <Send size={16} />
                Deliver Test Report
              </button>

            </>
          )}

        </div>

      </div>

      {/* Demonstration disclosure */}

      <div className="rounded-xl border border-pink-500/15 bg-pink-500/5 p-4 text-sm text-pink-300">
        Demonstration workspace. Calendar bookings and email
        operations are restricted to the configured test environment.
        Conversion represents a confirmed consultation, not revenue.
      </div>

      {notice && (
        <div className="flex items-center gap-3 rounded-xl border border-green-500/20 bg-green-500/10 p-4 text-sm text-green-400">
          <CheckCircle2 size={20} />
          {notice}
        </div>
      )}

      {error && (
        <div className="flex items-center gap-3 rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-400">
          <AlertCircle size={20} />
          {error}
        </div>
      )}

      {/* Metrics */}

      {loading ? (
        <div className="flex justify-center p-20">
          <LoaderCircle
            size={35}
            className="animate-spin text-pink-400"
          />
        </div>
      ) : (
        <>

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">

            {metrics.map(metric => (
              <MetricCard key={metric.label} {...metric} />
            ))}

          </div>

          {/* Performance information */}

          {page === 'performance' && analytics && (

            <div className="grid gap-4 lg:grid-cols-2">

              <div className="rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5">

                <h2 className="font-semibold text-white">
                  Model Usage
                </h2>

                <div className="mt-5 space-y-4">

                  {Object.entries(
                    analytics.ai_performance?.model_usage || {}
                  ).map(([model, count]) => (

                    <div
                      key={model}
                      className="flex items-center justify-between gap-3 rounded-xl bg-white/5 p-4"
                    >

                      <span className="break-all text-sm text-slate-300">
                        {model}
                      </span>

                      <span className="text-sm font-semibold text-pink-300">
                        {typeof count === 'object'
                          ? JSON.stringify(count)
                          : count}
                      </span>

                    </div>

                  ))}

                </div>

              </div>

              <div className="rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5">

                <h2 className="font-semibold text-white">
                  Unit Economics
                </h2>

                <div className="mt-5 space-y-4">

                  {[
                    [
                      'Estimated cost per lead',
                      formatCost(
                        analytics.unit_economics?.estimated_cost_per_lead_usd
                      )
                    ],
                    [
                      'Estimated cost per conversion',
                      formatCost(
                        analytics.unit_economics?.estimated_cost_per_conversion_usd
                      )
                    ],
                    [
                      'Requests with known cost',
                      analytics.unit_economics?.requests_with_known_cost ?? 0
                    ],
                    [
                      'Requests with unknown cost',
                      analytics.unit_economics?.requests_with_unknown_cost ?? 0
                    ]
                  ].map(([label, value]) => (

                    <div
                      key={label}
                      className="flex items-center justify-between gap-4 border-b border-white/5 pb-3"
                    >

                      <span className="text-sm text-slate-400">
                        {label}
                      </span>

                      <span className="font-semibold text-white">
                        {value}
                      </span>

                    </div>

                  ))}

                  <p className="text-xs leading-relaxed text-slate-500">
                    Estimates include recorded model usage only.
                    They exclude unlogged requests, infrastructure
                    and other operational costs. API success is
                    not a measure of response accuracy.
                  </p>

                </div>

              </div>

            </div>

          )}

          {/* Records table */}

          <div className="overflow-hidden rounded-2xl border border-white/10 bg-[var(--surface-glass)]">

            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 p-5">

              <div>

                <h2 className="text-lg font-semibold text-white">
                  {config.title} Records
                </h2>

                <p className="mt-1 text-xs text-slate-500">
                  {filteredRecords.length} of {records.length} loaded records
                </p>

              </div>

              <div className="flex flex-wrap gap-3">

                <div className="flex items-center gap-2 rounded-xl border border-white/10 bg-[var(--surface-input)] px-3">

                  <Search size={17} className="text-slate-500" />

                  <input
                    value={search}
                    onChange={event => setSearch(event.target.value)}
                    placeholder="Search records..."
                    className="bg-transparent py-3 text-sm text-white outline-none"
                  />

                </div>

                <select
                  value={filter}
                  onChange={event => setFilter(event.target.value)}
                  className="rounded-xl border border-white/10 bg-[var(--surface-input)] px-4 py-3 text-sm capitalize text-slate-300 outline-none"
                >

                  <option value="all">
                    All statuses
                  </option>

                  {availableStatuses.map(status => (
                    <option key={status} value={status}>
                      {formatText(status)}
                    </option>
                  ))}

                </select>

              </div>

            </div>

            <DataTable
              columns={columns}
              records={filteredRecords}
              onSelect={setSelected}
            />

          </div>

        </>
      )}

      {/* Details drawer */}

      {selected && (

        <div className="fixed inset-0 z-50 flex justify-end">

          <div
            className="absolute inset-0 bg-black/60 backdrop-blur-sm"
            onClick={() => setSelected(null)}
          />

          <aside className="relative h-full w-full max-w-2xl overflow-y-auto border-l border-white/10 bg-[var(--surface-nav)] p-6 shadow-2xl">

            <div className="flex items-center justify-between">

              <h2 className="text-xl font-semibold text-white">
                Record Details
              </h2>

              <button
                onClick={() => setSelected(null)}
                aria-label="Close record details"
                className="rounded-lg p-2 text-slate-400 hover:bg-white/10"
              >
                <X size={22} />
              </button>

            </div>

            <div className="mt-5">

              <StatusBadge status={recordStatus(selected)} />

            </div>

            {selected.lead_id && (

              <div className="mt-5 rounded-xl border border-white/10 bg-[var(--surface-glass)] p-5">

                <h3 className="font-semibold text-white">
                  {customerName(selected.lead_id)}
                </h3>

                <p className="mt-2 text-sm text-slate-400">
                  {companyName(selected.lead_id)}
                </p>

              </div>

            )}

            {/* Report content */}

            {page === 'reports' && (

              <>

                <div className="mt-5 rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5">

                  <h3 className="font-semibold text-white">
                    Management Report
                  </h3>

                  <div className="mt-4 whitespace-pre-wrap break-words text-sm leading-7 text-slate-300">
                    {selected.report_content ||
                      'Report content is not available.'}
                  </div>

                </div>

                <div className="mt-5 rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5">

                  <h3 className="font-semibold text-white">
                    Actionable Recommendations
                  </h3>

                  <div className="mt-4 space-y-3">

                    {(Array.isArray(selected.recommendations)
                      ? selected.recommendations
                      : []
                    ).map((item, index) => (

                      <div
                        key={index}
                        className="rounded-xl bg-pink-500/10 p-4 text-sm text-pink-200"
                      >

                        {index + 1}. {
                          typeof item === 'string'
                            ? item
                            : JSON.stringify(item)
                        }

                      </div>

                    ))}

                  </div>

                </div>

              </>

            )}

            {/* Follow-up message */}

            {page === 'followups' && selected.message && (

              <div className="mt-5 rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5">

                <h3 className="font-semibold text-white">
                  Generated Email Message
                </h3>

                <p className="mt-4 whitespace-pre-wrap break-words text-sm leading-7 text-slate-300">
                  {selected.message}
                </p>

              </div>

            )}

            {/* Google Calendar link */}

            {page === 'appointments' &&
              selected.status === 'confirmed' &&
              selected.calendar_event_id && (

                <a
                  href="https://calendar.google.com/calendar/"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-5 flex items-center justify-center gap-2 rounded-xl bg-pink-600 p-4 text-sm font-medium text-white hover:bg-pink-500"
                >

                  <ExternalLink size={16} />
                  Open Google Calendar

                </a>

              )}

            {/* Structured record fields */}

            <div className="mt-6 space-y-3">

              {Object.entries(selected)
                .filter(([key]) => ![
                  'report_content',
                  'recommendations',
                  'message'
                ].includes(key))
                .map(([key, value]) => (

                  <div
                    key={key}
                    className="rounded-xl border border-white/5 bg-white/[0.03] p-4"
                  >

                    <p className="text-xs capitalize text-slate-500">
                      {formatText(key)}
                    </p>

                    <div className="mt-2 whitespace-pre-wrap break-all text-sm text-slate-200">

                      {value == null
                        ? 'Not available'
                        : typeof value === 'object'
                          ? JSON.stringify(value, null, 2)
                          : String(value)}

                    </div>

                  </div>

                ))}

            </div>

          </aside>

        </div>

      )}

    </div>
  )
}