import { useState } from 'react'
import { motion } from 'framer-motion'
import {
  Zap,
  Lock,
  ArrowRight,
  Eye,
  EyeOff,
  LoaderCircle,
  ShieldCheck,
  Bot,
  BarChart3,
  Calendar
} from 'lucide-react'

import {
  setAccessKey,
  clearAccessKey,
  verifyAccess
} from '../services/api'

export default function Login({ onLogin }) {
  const [key, setKey] = useState('')
  const [showKey, setShowKey] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleLogin = async (event) => {
    event.preventDefault()
    setError('')
    setLoading(true)

    try {
      setAccessKey(key)

      await verifyAccess()

      onLogin()
    } catch (err) {
      clearAccessKey()

      setError(
        err.response?.status === 401
          ? 'Invalid access key. Please try again.'
          : 'Unable to connect to the backend.'
      )
    } finally {
      setLoading(false)
    }
  }

  const features = [
    {
      icon: Bot,
      title: 'Autonomous AI Agent',
      description: 'Intelligent customer conversations'
    },
    {
      icon: BarChart3,
      title: 'Sales Intelligence',
      description: 'Real-time performance analytics'
    },
    {
      icon: Calendar,
      title: 'Automated Operations',
      description: 'Bookings, follow-ups and reports'
    }
  ]

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#080c14] text-white">

      <div className="pointer-events-none absolute -left-40 -top-40 h-[500px] w-[500px] rounded-full bg-indigo-600/15 blur-[120px]" />

      <div className="pointer-events-none absolute -bottom-40 right-0 h-[500px] w-[500px] rounded-full bg-violet-600/10 blur-[120px]" />

      <div className="relative mx-auto grid min-h-screen max-w-7xl items-center gap-16 px-8 py-16 lg:grid-cols-2">

        {/* Brand and introduction */}

        <motion.div
          initial={{ opacity: 0, x: -25 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.6 }}
        >

          <div className="mb-12 flex items-center gap-3">

            <div className="rounded-2xl bg-indigo-600 p-3 shadow-lg shadow-indigo-600/30">
              <Zap size={28} />
            </div>

            <div>
              <h1 className="text-2xl font-bold tracking-tight">
                SalesPilot AI
              </h1>

              <p className="text-xs tracking-widest text-slate-400">
                AUTONOMOUS SALES PLATFORM
              </p>
            </div>

          </div>

          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-indigo-500/20 bg-indigo-500/10 px-4 py-2 text-xs text-indigo-300">
            <span className="h-2 w-2 rounded-full bg-indigo-400" />
            AI-Powered Sales Intelligence
          </div>

          <h2 className="text-4xl font-bold leading-tight tracking-tight md:text-6xl">

            Smarter sales.

            <span className="block bg-gradient-to-r from-indigo-400 to-violet-400 bg-clip-text text-transparent">
              Autonomous execution.
            </span>

          </h2>

          <p className="mt-6 max-w-lg text-lg leading-relaxed text-slate-400">
            Manage customer conversations, qualify leads,
            automate follow-ups and transform sales data
            into actionable business intelligence.
          </p>

          <div className="mt-10 space-y-5">

            {features.map((feature) => {
              const Icon = feature.icon

              return (
                <div
                  key={feature.title}
                  className="flex items-center gap-4"
                >

                  <div className="rounded-xl border border-indigo-500/20 bg-indigo-500/10 p-3 text-indigo-400">
                    <Icon size={22} />
                  </div>

                  <div>
                    <h3 className="font-medium">
                      {feature.title}
                    </h3>

                    <p className="text-sm text-slate-400">
                      {feature.description}
                    </p>
                  </div>

                </div>
              )
            })}

          </div>

        </motion.div>

        {/* Login card */}

        <motion.div
          initial={{ opacity: 0, y: 25 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.15 }}
          className="mx-auto w-full max-w-md"
        >

          <div className="rounded-3xl border border-white/10 bg-white/[0.04] p-8 shadow-2xl backdrop-blur-xl md:p-10">

            <div className="mb-7 inline-flex rounded-2xl border border-indigo-500/20 bg-indigo-500/10 p-4 text-indigo-400">
              <Lock size={28} />
            </div>

            <h2 className="text-3xl font-bold">
              Welcome back
            </h2>

            <p className="mt-2 text-sm text-slate-400">
              Access your SalesPilot AI workspace.
            </p>

            <form
              onSubmit={handleLogin}
              className="mt-8 space-y-6"
            >

              <div>

                <label
                  htmlFor="access-key"
                  className="mb-2 block text-sm font-medium text-slate-300"
                >
                  Workspace access key
                </label>

                <div className="relative">

                  <input
                    id="access-key"
                    type={showKey ? 'text' : 'password'}
                    value={key}
                    onChange={(e) => setKey(e.target.value)}
                    placeholder="Enter your access key"
                    required
                    autoComplete="off"
                    className="w-full rounded-xl border border-white/10 bg-black/20 px-4 py-4 pr-12 text-sm outline-none transition focus:border-indigo-500"
                  />

                  <button
                    type="button"
                    aria-label={showKey ? 'Hide key' : 'Show key'}
                    onClick={() => setShowKey(!showKey)}
                    className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400"
                  >
                    {showKey
                      ? <EyeOff size={18} />
                      : <Eye size={18} />}
                  </button>

                </div>

              </div>

              {error && (
                <div role="alert" className="rounded-xl border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-400">
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading || !key.trim()}
                className="flex w-full items-center justify-center gap-3 rounded-xl bg-indigo-600 px-5 py-4 font-semibold transition hover:bg-indigo-500"
              >

                {loading ? (
                  <>
                    <LoaderCircle
                      size={20}
                      className="animate-spin"
                    />
                    Verifying access...
                  </>
                ) : (
                  <>
                    Access workspace
                    <ArrowRight size={19} />
                  </>
                )}

              </button>

            </form>

            <div className="mt-8 flex items-center justify-center gap-2 text-xs text-slate-500">
              <ShieldCheck size={16} />
              Protected demonstration workspace
            </div>

          </div>

          <p className="mt-6 text-center text-xs text-slate-500">
            SalesPilot AI · Recruitment Sales Intelligence
          </p>

        </motion.div>

      </div>

    </div>
  )
}