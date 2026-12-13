import { useEffect, useState } from 'react'
import {
  Users,
  Search,
  RefreshCw,
  UserCheck,
  Target,
  Ban,
  Building2,
  X,
  LoaderCircle,
  AlertCircle,
  MessageSquare,
  ArrowUpRight
} from 'lucide-react'

import { getLeads, getConversations } from '../services/api'

const statusColors = {
  new: 'bg-slate-500/10 text-slate-300',
  contacted: 'bg-blue-500/10 text-blue-300',
  qualified: 'bg-pink-500/10 text-pink-300',
  negotiation: 'bg-amber-500/10 text-amber-300',
  converted: 'bg-green-500/10 text-green-300',
  lost: 'bg-red-500/10 text-red-300',
  escalated: 'bg-orange-500/10 text-orange-300',
  opted_out: 'bg-red-500/10 text-red-300'
}

const statuses = [
  'all',
  'new',
  'contacted',
  'qualified',
  'negotiation',
  'converted',
  'lost',
  'escalated',
  'opted_out'
]

function formatStatus(value) {
  return String(value || 'unknown').replaceAll('_', ' ')
}

function StatusBadge({ status }) {
  return (
    <span className={`inline-flex rounded-full px-3 py-1 text-xs font-medium capitalize ${
      statusColors[status] || statusColors.new
    }`}>
      {formatStatus(status)}
    </span>
  )
}

function ScoreBar({ score }) {
  const value = Math.max(
    0,
    Math.min(100, Number(score || 0))
  )

  return (
    <div className="min-w-[100px]">
      <div className="mb-2 flex justify-between text-xs">
        <span className="text-slate-400">Score</span>
        <span className="font-semibold text-white">
          {value}/100
        </span>
      </div>

      <div className="h-1.5 overflow-hidden rounded-full bg-slate-800">
        <div
          className={`h-full rounded-full ${
            value >= 70
              ? 'bg-green-500'
              : value >= 40
                ? 'bg-amber-500'
                : 'bg-slate-500'
          }`}
          style={{ width: `${value}%` }}
        />
      </div>
    </div>
  )
}

export default function LeadManagement({ onNavigate }) {
  const [leads, setLeads] = useState([])
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('all')
  const [selectedLead, setSelectedLead] = useState(null)
  const [conversations, setConversations] = useState([])
  const [loading, setLoading] = useState(true)
  const [historyLoading, setHistoryLoading] = useState(false)
  const [error, setError] = useState('')
  const [historyError, setHistoryError] = useState('')

  async function loadLeads() {
    setLoading(true)
    setError('')

    try {
      const result = await getLeads()

      setLeads(
        (result.leads || []).filter(
          lead => lead.source === 'test'
        )
      )
    } catch {
      setError('Unable to retrieve customer records.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadLeads()
  }, [])

  useEffect(() => {
    if (!selectedLead) return

    let cancelled = false

    setHistoryLoading(true)
    setHistoryError('')
    setConversations([])

    getConversations(selectedLead.id)
      .then(result => {
        if (cancelled) return

        setConversations(
          (result.conversations || [])
            .filter(item =>
              ['user', 'assistant'].includes(item.role)
            )
            .sort(
              (a, b) =>
                new Date(a.created_at) -
                new Date(b.created_at)
            )
        )
      })
      .catch(() => {
        if (!cancelled) {
          setHistoryError('Unable to load conversation history.')
        }
      })
      .finally(() => {
        if (!cancelled) setHistoryLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [selectedLead])

  const filteredLeads = leads.filter(lead => {
    const query = search.trim().toLowerCase()

    const matchesSearch = [
      lead.name,
      lead.company,
      lead.industry,
      lead.hiring_requirement,
      lead.intent
    ].some(value =>
      String(value || '').toLowerCase().includes(query)
    )

    const matchesStatus =
      status === 'all' || lead.status === status

    return matchesSearch && matchesStatus
  })

  const stats = [
    {
      label: 'Total Leads',
      value: leads.length,
      icon: Users,
      color: 'text-pink-400'
    },
    {
      label: 'Qualified Status',
      value: leads.filter(
        lead => lead.status === 'qualified'
      ).length,
      icon: UserCheck,
      color: 'text-blue-400'
    },
    {
      label: 'Converted',
      value: leads.filter(
        lead => lead.status === 'converted'
      ).length,
      icon: Target,
      color: 'text-green-400'
    },
    {
      label: 'Opted Out',
      value: leads.filter(
        lead => lead.opted_out
      ).length,
      icon: Ban,
      color: 'text-red-400'
    }
  ]

  return (
    <div className="space-y-6">

      {/* Page header */}

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-pink-400">
            CUSTOMER RELATIONSHIP MANAGEMENT
          </p>

          <h1 className="mt-2 text-3xl font-bold text-white">
            Lead Management
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Monitor customer profiles, qualification and sales activity.
          </p>
        </div>

        <button
          onClick={loadLeads}
          disabled={loading}
          className="flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-slate-300 hover:bg-white/10"
        >
          <RefreshCw
            size={16}
            className={loading ? 'animate-spin' : ''}
          />
          Refresh leads
        </button>
      </div>

      {/* Summary cards */}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map(({ label, value, icon: Icon, color }) => (
          <div
            key={label}
            className="rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5"
          >
            <Icon size={23} className={color} />

            <p className="mt-4 text-sm text-slate-400">
              {label}
            </p>

            <h2 className="mt-2 text-3xl font-bold text-white">
              {value}
            </h2>
          </div>
        ))}
      </div>

      {/* Lead table */}

      <div className="overflow-hidden rounded-2xl border border-white/10 bg-[var(--surface-glass)]">

        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 p-5">
          <div>
            <h2 className="text-lg font-semibold text-white">
              Customer Directory
            </h2>

            <p className="mt-1 text-xs text-slate-500">
              {filteredLeads.length} of {leads.length} demonstration customers
            </p>
          </div>

          <div className="flex flex-wrap gap-3">
            <div className="flex items-center gap-2 rounded-xl border border-white/10 bg-[var(--surface-input)] px-3">
              <Search size={17} className="text-slate-500" />

              <input
                value={search}
                onChange={event => setSearch(event.target.value)}
                placeholder="Search customers..."
                className="min-w-0 bg-transparent py-3 text-sm text-white outline-none"
              />
            </div>

            <select
              value={status}
              onChange={event => setStatus(event.target.value)}
              className="rounded-xl border border-white/10 bg-[var(--surface-input)] px-4 py-3 text-sm capitalize text-slate-300 outline-none"
            >
              {statuses.map(item => (
                <option key={item} value={item}>
                  {item === 'all'
                    ? 'All statuses'
                    : formatStatus(item)}
                </option>
              ))}
            </select>
          </div>
        </div>

        {loading ? (
          <div className="flex justify-center p-16">
            <LoaderCircle
              size={32}
              className="animate-spin text-pink-400"
            />
          </div>
        ) : error ? (
          <div className="flex items-center gap-3 p-8 text-sm text-red-400">
            <AlertCircle size={20} />
            {error}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full whitespace-nowrap text-left text-sm">

              <thead className="border-b border-white/10 bg-white/[0.02] text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  {[
                    'Customer',
                    'Requirement',
                    'Budget',
                    'Status',
                    'Qualification',
                    'Intent',
                    'Action'
                  ].map(label => (
                    <th key={label} className="px-5 py-4">
                      {label}
                    </th>
                  ))}
                </tr>
              </thead>

              <tbody>
                {filteredLeads.map(lead => (
                  <tr
                    key={lead.id}
                    className="border-b border-white/5 transition hover:bg-white/[0.03]"
                  >
                    <td className="px-5 py-5">
                      <div className="flex items-center gap-3">
                        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-pink-500/10 font-semibold text-pink-300">
                          {(lead.name || 'C')
                            .charAt(0)
                            .toUpperCase()}
                        </div>

                        <div>
                          <p className="font-medium text-white">
                            {lead.name || 'Customer'}
                          </p>

                          <p className="mt-1 text-xs text-slate-500">
                            {lead.company || 'Unknown company'}
                          </p>
                        </div>
                      </div>
                    </td>

                    <td className="max-w-[220px] truncate px-5 py-5 text-slate-300">
                      {lead.hiring_requirement || 'Not specified'}
                    </td>

                    <td className="px-5 py-5 text-slate-300">
                      {lead.budget != null
                        ? `₹${Number(lead.budget).toLocaleString('en-IN')}`
                        : 'Unknown'}
                    </td>

                    <td className="px-5 py-5">
                      <StatusBadge status={lead.status} />
                    </td>

                    <td className="px-5 py-5">
                      <ScoreBar score={lead.lead_score} />
                    </td>

                    <td className="px-5 py-5 capitalize text-slate-300">
                      {formatStatus(lead.intent)}
                    </td>

                    <td className="px-5 py-5">
                      <button
                        onClick={() => setSelectedLead(lead)}
                        className="flex items-center gap-1 rounded-lg bg-pink-500/10 px-3 py-2 text-xs font-medium text-pink-300 hover:bg-pink-500/20"
                      >
                        View Profile
                        <ArrowUpRight size={14} />
                      </button>
                    </td>
                  </tr>
                ))}

                {filteredLeads.length === 0 && (
                  <tr>
                    <td
                      colSpan={7}
                      className="p-12 text-center text-slate-500"
                    >
                      No matching customers found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Customer profile drawer */}

      {selectedLead && (
        <div className="fixed inset-0 z-50 flex justify-end">

          <div
            className="absolute inset-0 bg-black/60 backdrop-blur-sm"
            onClick={() => setSelectedLead(null)}
          />

          <aside className="relative h-full w-full max-w-xl overflow-y-auto border-l border-white/10 bg-[var(--surface-nav)] p-6 shadow-2xl">

            <div className="flex items-center justify-between">
              <h2 className="text-xl font-semibold text-white">
                Customer Profile
              </h2>

              <button
                onClick={() => setSelectedLead(null)}
                aria-label="Close customer profile"
                className="rounded-lg p-2 text-slate-400 hover:bg-white/10"
              >
                <X size={22} />
              </button>
            </div>

            <div className="mt-6 rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5">
              <div className="flex items-center gap-4">
                <div className="rounded-xl bg-pink-500/15 p-4">
                  <Building2
                    size={26}
                    className="text-pink-400"
                  />
                </div>

                <div>
                  <h3 className="text-xl font-bold text-white">
                    {selectedLead.name}
                  </h3>

                  <p className="mt-1 text-sm text-slate-400">
                    {selectedLead.company}
                  </p>
                </div>
              </div>

              <div className="mt-5">
                <StatusBadge status={selectedLead.status} />
              </div>

              <div className="mt-6">
                <ScoreBar score={selectedLead.lead_score} />
              </div>
            </div>

            {/* Profile information */}

            <div className="mt-6 grid grid-cols-2 gap-4">
              {[
                ['Industry', selectedLead.industry],
                ['Intent', selectedLead.intent],
                ['Hiring requirement', selectedLead.hiring_requirement],
                [
                  'Budget',
                  selectedLead.budget != null
                    ? `₹${Number(selectedLead.budget).toLocaleString('en-IN')}`
                    : null
                ],
                ['Timeline', selectedLead.timeline],
                [
                  'Decision maker',
                  selectedLead.decision_maker == null
                    ? 'Unknown'
                    : selectedLead.decision_maker
                      ? 'Yes'
                      : 'No'
                ],
                [
                  'Email consent',
                  selectedLead.email_consent
                    ? 'Granted'
                    : 'Not granted'
                ],
                [
                  'Communication',
                  selectedLead.opted_out
                    ? 'Stopped'
                    : 'Not opted out'
                ],
                ['Source', selectedLead.source],
                [
                  'Created',
                  selectedLead.created_at
                    ? new Date(
                        selectedLead.created_at
                      ).toLocaleDateString('en-IN')
                    : null
                ]
              ].map(([label, value]) => (
                <div
                  key={label}
                  className="rounded-xl border border-white/5 bg-white/[0.03] p-4"
                >
                  <p className="text-xs text-slate-500">
                    {label}
                  </p>

                  <p className="mt-2 break-words text-sm text-slate-200">
                    {value ?? 'Not identified'}
                  </p>
                </div>
              ))}
            </div>

            {/* AI summary */}

            <div className="mt-6 rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5">
              <h3 className="font-semibold text-white">
                AI Conversation Summary
              </h3>

              <p className="mt-3 text-sm leading-relaxed text-slate-400">
                {selectedLead.summary ||
                  'No conversation summary available.'}
              </p>
            </div>

            {/* Objections */}

            <div className="mt-4 rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5">
              <h3 className="font-semibold text-white">
                Customer Objections
              </h3>

              <div className="mt-4 space-y-3">
                {Array.isArray(selectedLead.objections) &&
                selectedLead.objections.length > 0 ? (
                  selectedLead.objections.map((item, index) => (
                    <div
                      key={index}
                      className="rounded-lg border border-amber-500/10 bg-amber-500/5 p-3 text-sm text-amber-300"
                    >
                      {typeof item === 'string'
                        ? item
                        : item.reason ||
                          item.objection ||
                          item.category ||
                          JSON.stringify(item)}
                    </div>
                  ))
                ) : (
                  <p className="text-sm text-slate-500">
                    No objections recorded.
                  </p>
                )}
              </div>

              {selectedLead.lost_reason && (
                <div className="mt-4 border-t border-white/10 pt-4">
                  <p className="text-xs text-slate-500">
                    Lost reason
                  </p>

                  <p className="mt-2 text-sm text-red-300">
                    {selectedLead.lost_reason}
                  </p>
                </div>
              )}
            </div>

            {/* Conversation history */}

            <div className="mt-4 rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5">
              <div className="flex items-center gap-2">
                <MessageSquare
                  size={18}
                  className="text-pink-400"
                />

                <h3 className="font-semibold text-white">
                  Conversation History
                </h3>
              </div>

              <div className="mt-5 max-h-[450px] space-y-4 overflow-y-auto">
                {historyLoading ? (
                  <LoaderCircle
                    size={24}
                    className="animate-spin text-pink-400"
                  />
                ) : historyError ? (
                  <p className="text-sm text-red-400">
                    {historyError}
                  </p>
                ) : conversations.length === 0 ? (
                  <p className="text-sm text-slate-500">
                    No conversation history available.
                  </p>
                ) : (
                  conversations.map((item, index) => (
                    <div
                      key={item.id || index}
                      className={`rounded-xl p-4 ${
                        item.role === 'user'
                          ? 'bg-pink-500/10'
                          : 'bg-white/5'
                      }`}
                    >
                      <p className="text-xs font-semibold text-pink-300">
                        {item.role === 'user'
                          ? 'Customer'
                          : 'SalesPilot AI'}
                      </p>

                      <p className="mt-2 whitespace-pre-wrap break-words text-sm leading-relaxed text-slate-300">
                        {item.message}
                      </p>

                      <p className="mt-3 text-[10px] text-slate-500">
                        {new Date(item.created_at).toLocaleString()}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </div>

            <button
              onClick={() => {
                setSelectedLead(null)
                onNavigate('agent')
              }}
              className="mt-6 flex w-full items-center justify-center gap-2 rounded-xl bg-pink-600 px-5 py-4 text-sm font-semibold text-white hover:bg-pink-500"
            >
              <MessageSquare size={18} />
              Open AI Sales Agent
            </button>

          </aside>
        </div>
      )}
    </div>
  )
}