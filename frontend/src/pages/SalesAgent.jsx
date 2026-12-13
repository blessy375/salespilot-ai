import { useEffect, useRef, useState } from 'react'
import {
  Bot,
  User,
  Send,
  Plus,
  Users,
  Building2,
  LoaderCircle,
  ShieldCheck,
  Wrench,
  Target,
  Ban,
  MessageSquare,
  AlertCircle,
  CheckCircle2
} from 'lucide-react'

import {
  getLeads,
  createLead,
  getLead,
  sendMessage,
  getConversations,
  optOut
} from '../services/api'

const initialForm = {
  name: '',
  company: '',
  industry: '',
  hiring_requirement: '',
  email_consent: false
}

const suggestions = [
  'We need to hire 10 Python developers.',
  'Can you offer a 70% discount?',
  'How are you different from competitors?',
  'I am interested, but I need more time.',
  'Please do not contact me again.'
]

export default function SalesAgent() {
  const [leads, setLeads] = useState([])
  const [selectedLead, setSelectedLead] = useState(null)
  const [messages, setMessages] = useState([])
  const [message, setMessage] = useState('')
  const [tools, setTools] = useState([])
  const [form, setForm] = useState(initialForm)
  const [showForm, setShowForm] = useState(false)
  const [loading, setLoading] = useState(false)
  const [initialLoading, setInitialLoading] = useState(true)
  const [error, setError] = useState('')
  const [latency, setLatency] = useState(null)

  const bottomRef = useRef(null)

  async function loadLeads() {
    const result = await getLeads()

    const testLeads = (result.leads || []).filter(
      lead => lead.source === 'test'
    )

    setLeads(testLeads)
    return testLeads
  }

  useEffect(() => {
    loadLeads()
      .catch(() => setError('Unable to load customers.'))
      .finally(() => setInitialLoading(false))
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: 'smooth'
    })
  }, [messages, loading])

  async function selectLead(lead) {
    if (loading) return

    setLoading(true)
    setError('')
    setMessages([])
    setTools([])
    setLatency(null)
    setSelectedLead(lead)

    try {
      const [profile, history] = await Promise.all([
        getLead(lead.id),
        getConversations(lead.id)
      ])

      setSelectedLead(profile.lead)

      const conversations = (
        history.conversations || []
      )
        .filter(item =>
          ['user', 'assistant'].includes(item.role)
        )
        .sort(
          (a, b) =>
            new Date(a.created_at) -
            new Date(b.created_at)
        )

      setMessages(conversations)
    } catch {
      setError('Unable to load conversation history.')
    } finally {
      setLoading(false)
    }
  }

  async function handleCreateLead(event) {
    event.preventDefault()

    if (!form.name.trim() || !form.company.trim()) {
      setError('Name and company are required.')
      return
    }

    setLoading(true)
    setError('')

    try {
      const result = await createLead(form)

      if (!result.success || !result.lead) {
        throw new Error('Customer creation failed.')
      }

      setSelectedLead(result.lead)
      setMessages([])
      setTools([])
      setLatency(null)
      setForm(initialForm)
      setShowForm(false)

      await loadLeads()
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.message ||
        'Unable to create customer.'
      )
    } finally {
      setLoading(false)
    }
  }

  async function handleSend(text = message) {
    const content = text.trim()

    if (
      !content ||
      !selectedLead ||
      loading ||
      selectedLead.opted_out
    ) return

    const leadId = selectedLead.id

    setMessage('')
    setError('')
    setTools([])
    setLoading(true)

    setMessages(previous => [
      ...previous,
      {
        role: 'user',
        message: content,
        created_at: new Date().toISOString()
      }
    ])

    try {
      const result = await sendMessage(leadId, content)

      if (result.response) {
        setMessages(previous => [
          ...previous,
          {
            role: 'assistant',
            message: result.response,
            created_at: new Date().toISOString()
          }
        ])
      }

      setTools(result.tools_executed || [])
      setLatency(result.latency_ms ?? null)

      if (!result.success) {
        setError(
          'The agent encountered an error. Check the conversation before retrying.'
        )
      }

      const profile = await getLead(leadId)
      setSelectedLead(profile.lead)

      await loadLeads()
    } catch {
      setError(
        'Request failed. Some actions may already have completed. Reload the conversation before retrying.'
      )
    } finally {
      setLoading(false)
    }
  }

  async function handleOptOut() {
    if (!selectedLead || loading) return

    const confirmed = window.confirm(
      'Stop communication and cancel pending follow-ups for this customer?'
    )

    if (!confirmed) return

    setLoading(true)
    setError('')

    try {
      await optOut(selectedLead.id)

      const profile = await getLead(selectedLead.id)
      setSelectedLead(profile.lead)

      await loadLeads()
    } catch {
      setError('Unable to complete the opt-out request.')
    } finally {
      setLoading(false)
    }
  }

  const score = Math.max(
    0,
    Math.min(100, Number(selectedLead?.lead_score || 0))
  )

  return (
    <div className="space-y-6">

      {/* Page heading */}

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-pink-400">
            AUTONOMOUS SALES ENGINE
          </p>

          <h1 className="mt-2 text-3xl font-bold text-white">
            AI Sales Agent
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Manage intelligent customer conversations and sales actions.
          </p>
        </div>

        <button
          disabled={loading}
          onClick={() => setShowForm(!showForm)}
          className="flex items-center gap-2 rounded-xl bg-pink-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-pink-500"
        >
          <Plus size={18} />
          New Customer
        </button>
      </div>

      {/* Error message */}

      {error && (
        <div className="flex items-center gap-3 rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-300">
          <AlertCircle size={18} />
          {String(error)}
        </div>
      )}

      {/* Create customer form */}

      {showForm && (
        <form
          onSubmit={handleCreateLead}
          className="space-y-5 rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-6"
        >
          <h2 className="text-xl font-semibold text-white">
            Create Demonstration Customer
          </h2>

          <p className="text-sm text-slate-400">
            Use synthetic customer information only.
          </p>

          <div className="grid gap-4 md:grid-cols-2">
            {[
              ['name', 'Customer name'],
              ['company', 'Company name'],
              ['industry', 'Industry'],
              ['hiring_requirement', 'Hiring requirement']
            ].map(([key, label]) => (
              <label key={key} className="space-y-2">
                <span className="text-sm text-slate-400">
                  {label}
                </span>

                <input
                  value={form[key]}
                  required={['name', 'company'].includes(key)}
                  onChange={event =>
                    setForm(previous => ({
                      ...previous,
                      [key]: event.target.value
                    }))
                  }
                  className="w-full rounded-xl border border-white/10 bg-[var(--surface-input)] px-4 py-3 text-white outline-none focus:border-pink-500"
                  placeholder={label}
                />
              </label>
            ))}
          </div>

          <label className="flex items-center gap-3 text-sm text-slate-300">
            <input
              type="checkbox"
              checked={form.email_consent}
              onChange={event =>
                setForm(previous => ({
                  ...previous,
                  email_consent: event.target.checked
                }))
              }
              className="accent-pink-500"
            />

            Simulate customer consent for test follow-ups
          </label>

          <div className="flex gap-3">
            <button
              type="submit"
              disabled={loading}
              className="rounded-xl bg-pink-600 px-5 py-3 text-sm text-white"
            >
              Create Customer
            </button>

            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="rounded-xl border border-white/10 px-5 py-3 text-sm text-slate-400"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      {/* Main workspace */}

      <div className="grid min-w-0 gap-4 xl:grid-cols-[240px_minmax(0,1fr)_280px]">

        {/* Customer list */}

        <aside className="rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-4">
          <div className="mb-5 flex items-center gap-2">
            <Users size={19} className="text-pink-400" />

            <h2 className="font-semibold text-white">
              Customers
            </h2>

            <span className="ml-auto text-xs text-slate-500">
              {leads.length}
            </span>
          </div>

          <div className="max-h-[650px] space-y-2 overflow-y-auto">
            {initialLoading && (
              <p className="text-sm text-slate-400">
                Loading customers...
              </p>
            )}

            {!initialLoading && leads.length === 0 && (
              <p className="text-sm text-slate-500">
                Create your first customer.
              </p>
            )}

            {leads.map(lead => (
              <button
                key={lead.id}
                disabled={loading}
                onClick={() => selectLead(lead)}
                className={`w-full rounded-xl border p-3 text-left transition ${
                  selectedLead?.id === lead.id
                    ? 'border-pink-500/40 bg-pink-500/10'
                    : 'border-transparent hover:bg-white/5'
                }`}
              >
                <div className="flex items-center gap-3">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-pink-500/15 text-pink-300">
                    <User size={17} />
                  </div>

                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-white">
                      {lead.name || 'Customer'}
                    </p>

                    <p className="truncate text-xs text-slate-500">
                      {lead.company || 'No company'}
                    </p>
                  </div>
                </div>

                <div className="mt-3 flex items-center justify-between">
                  <span className="text-xs capitalize text-slate-400">
                    {lead.status?.replaceAll('_', ' ')}
                  </span>

                  <span className="text-xs font-medium text-pink-300">
                    {lead.lead_score || 0}/100
                  </span>
                </div>
              </button>
            ))}
          </div>
        </aside>

        {/* Conversation */}

        <section className="flex min-h-[650px] min-w-0 flex-col overflow-hidden rounded-2xl border border-white/10 bg-[var(--surface-glass)]">

          <header className="flex items-center gap-3 border-b border-white/10 p-5">
            <div className="rounded-xl bg-pink-600 p-3">
              <Bot size={23} className="text-white" />
            </div>

            <div>
              <h2 className="font-semibold text-white">
                SalesPilot Agent
              </h2>

              <p className="mt-1 text-xs text-slate-400">
                {selectedLead
                  ? `Conversation with ${selectedLead.name}`
                  : 'Select a demonstration customer'}
              </p>
            </div>

            <span className="ml-auto text-xs text-pink-300">
              Demo
            </span>
          </header>

          <div className="h-[500px] flex-1 space-y-5 overflow-y-auto p-5">

            {messages.length === 0 && (
              <div className="flex min-h-[350px] flex-col items-center justify-center text-center">
                <div className="rounded-2xl bg-pink-500/10 p-5">
                  <MessageSquare
                    size={36}
                    className="text-pink-400"
                  />
                </div>

                <h3 className="mt-5 text-xl font-semibold text-white">
                  {selectedLead
                    ? 'Start a conversation'
                    : 'Welcome to SalesPilot Agent'}
                </h3>

                <p className="mt-3 max-w-sm text-sm leading-relaxed text-slate-400">
                  {selectedLead
                    ? 'Simulate a customer message to test qualification, service recommendations and autonomous actions.'
                    : 'Create or select a customer to begin.'}
                </p>
              </div>
            )}

            {messages.map((item, index) => (
              <div
                key={`${item.created_at}-${index}`}
                className={`flex items-start gap-3 ${
                  item.role === 'user'
                    ? 'flex-row-reverse'
                    : ''
                }`}
              >
                <div className={`rounded-xl p-2.5 ${
                  item.role === 'user'
                    ? 'bg-slate-700'
                    : 'bg-pink-600'
                }`}>
                  {item.role === 'user'
                    ? <User size={18} />
                    : <Bot size={18} />}
                </div>

                <div className={`max-w-[85%] whitespace-pre-wrap break-words rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  item.role === 'user'
                    ? 'bg-pink-600 text-white'
                    : 'border border-white/10 bg-[var(--surface-message)] text-slate-200'
                }`}>
                  {item.message}
                </div>
              </div>
            ))}

            {loading && (
              <div className="flex items-center gap-3 text-sm text-slate-400">
                <LoaderCircle
                  size={20}
                  className="animate-spin text-pink-400"
                />
                Processing request...
              </div>
            )}

            <div ref={bottomRef} />
          </div>

          {/* Suggested messages */}

          {selectedLead && !selectedLead.opted_out && (
            <div className="flex gap-2 overflow-x-auto px-4 pb-3">
              {suggestions.map(text => (
                <button
                  key={text}
                  disabled={loading}
                  onClick={() => setMessage(text)}
                  className="shrink-0 rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-xs text-slate-400 hover:text-white"
                >
                  {text}
                </button>
              ))}
            </div>
          )}

          {/* Message input */}

          <form
            onSubmit={event => {
              event.preventDefault()
              handleSend()
            }}
            className="border-t border-white/10 p-4"
          >
            {selectedLead?.opted_out ? (
              <div className="flex items-center gap-3 rounded-xl bg-red-500/10 p-4 text-sm text-red-300">
                <Ban size={18} />
                Communication stopped for this customer.
              </div>
            ) : (
              <div className="flex items-end gap-3">
                <textarea
                  rows={2}
                  value={message}
                  disabled={!selectedLead || loading}
                  onChange={event =>
                    setMessage(event.target.value)
                  }
                  onKeyDown={event => {
                    if (
                      event.key === 'Enter' &&
                      !event.shiftKey
                    ) {
                      event.preventDefault()
                      handleSend()
                    }
                  }}
                  placeholder="Enter a customer message..."
                  className="min-w-0 flex-1 resize-none rounded-xl border border-white/10 bg-[var(--surface-input)] p-3 text-sm text-white outline-none focus:border-pink-500"
                />

                <button
                  type="submit"
                  disabled={
                    !selectedLead ||
                    !message.trim() ||
                    loading
                  }
                  className="rounded-xl bg-pink-600 p-4 text-white hover:bg-pink-500"
                  aria-label="Send message"
                >
                  <Send size={20} />
                </button>
              </div>
            )}

            <p className="mt-3 text-center text-[11px] text-slate-500">
              AI-generated responses · Controlled demonstration
            </p>
          </form>
        </section>

        {/* Customer intelligence */}

        <aside className="space-y-4">

          <div className="rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5">
            <div className="flex items-center gap-2">
              <Target size={19} className="text-pink-400" />

              <h2 className="font-semibold text-white">
                Lead Intelligence
              </h2>
            </div>

            {selectedLead ? (
              <>
                <div className="mt-5 flex items-center gap-3">
                  <Building2
                    size={20}
                    className="text-slate-400"
                  />

                  <div className="min-w-0">
                    <p className="break-words text-sm font-semibold text-white">
                      {selectedLead.company}
                    </p>

                    <p className="text-xs text-slate-500">
                      {selectedLead.name}
                    </p>
                  </div>
                </div>

                <div className="mt-6">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-400">
                      Qualification score
                    </span>

                    <span className="text-lg font-bold text-pink-300">
                      {score}/100
                    </span>
                  </div>

                  <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-800">
                    <div
                      className="h-full rounded-full bg-pink-500 transition-all duration-500"
                      style={{ width: `${score}%` }}
                    />
                  </div>
                </div>

                <div className="mt-6 space-y-4">
                  {[
                    ['Status', selectedLead.status],
                    ['Intent', selectedLead.intent],
                    ['Requirement', selectedLead.hiring_requirement],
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
                    ]
                  ].map(([label, value]) => (
                    <div key={label}>
                      <p className="text-xs text-slate-500">
                        {label}
                      </p>

                      <p className="mt-1 break-words text-sm capitalize text-slate-200">
                        {String(value ?? 'Not identified').replaceAll('_', ' ')}
                      </p>
                    </div>
                  ))}
                </div>

                <button
                  disabled={loading || selectedLead.opted_out}
                  onClick={handleOptOut}
                  className="mt-6 flex w-full items-center justify-center gap-2 rounded-xl border border-red-500/20 bg-red-500/5 px-3 py-3 text-xs text-red-400"
                >
                  <Ban size={15} />

                  {selectedLead.opted_out
                    ? 'Opted out'
                    : 'Stop communication'}
                </button>
              </>
            ) : (
              <p className="mt-5 text-sm text-slate-500">
                Select a customer to view intelligence.
              </p>
            )}
          </div>

          {/* Tool execution */}

          <div className="rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5">
            <div className="flex items-center gap-2">
              <Wrench size={18} className="text-pink-400" />

              <h2 className="font-semibold text-white">
                Tool Execution
              </h2>
            </div>

            <p className="mt-2 text-xs text-slate-500">
              Actions from the latest AI response
            </p>

            <div className="mt-4 space-y-3">
              {tools.length === 0 && (
                <p className="text-sm text-slate-500">
                  No tool executions recorded.
                </p>
              )}

              {tools.map((tool, index) => (
                <div
                  key={index}
                  className="flex items-center gap-2 rounded-lg bg-white/5 p-3"
                >
                  {tool.success === true ? (
                    <CheckCircle2
                      size={17}
                      className="shrink-0 text-green-400"
                    />
                  ) : (
                    <AlertCircle
                      size={17}
                      className="shrink-0 text-amber-400"
                    />
                  )}

                  <div className="min-w-0">
                    <p className="break-words text-xs text-slate-300">
                      {String(
                        tool.tool_name ||
                        tool.tool ||
                        tool.name ||
                        'Agent action'
                      ).replaceAll('_', ' ')}
                    </p>

                    <p className="mt-1 text-[10px] text-slate-500">
                      {tool.success === true
                        ? 'Successful'
                        : tool.success === false
                          ? 'Failed'
                          : 'Status unavailable'}
                    </p>
                  </div>
                </div>
              ))}
            </div>

            {latency !== null && (
              <p className="mt-4 text-xs text-slate-400">
                Agent latency: {(latency / 1000).toFixed(2)}s
              </p>
            )}
          </div>

          {/* Customer objections */}

          <div className="rounded-2xl border border-white/10 bg-[var(--surface-glass)] p-5">
            <div className="flex items-center gap-2">
              <ShieldCheck
                size={18}
                className="text-pink-400"
              />

              <h2 className="font-semibold text-white">
                Customer Objections
              </h2>
            </div>

            <div className="mt-4 space-y-2">
              {Array.isArray(selectedLead?.objections) &&
              selectedLead.objections.length > 0 ? (
                selectedLead.objections.map((item, index) => (
                  <div
                    key={index}
                    className="rounded-lg border border-amber-500/10 bg-amber-500/5 p-3 text-xs text-amber-300"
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
                  No objections identified.
                </p>
              )}
            </div>

            {selectedLead?.summary && (
              <div className="mt-5 border-t border-white/10 pt-4">
                <p className="text-xs font-semibold text-slate-400">
                  Conversation Summary
                </p>

                <p className="mt-2 text-xs leading-relaxed text-slate-400">
                  {selectedLead.summary}
                </p>
              </div>
            )}
          </div>

        </aside>
      </div>
    </div>
  )
}