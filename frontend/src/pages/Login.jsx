import { useEffect, useRef } from 'react'

import {
  setAccessKey,
  clearAccessKey,
  verifyAccess
} from '../services/api'

export default function Login({ onLogin }) {
  const iframeRef = useRef(null)

  useEffect(() => {
    const handleMessage = async (event) => {
      if (event.source !== iframeRef.current?.contentWindow) return

      if (event.data?.type === 'salespilot-login') {
        const key = String(event.data.key || '').trim()

        if (!key) {
          iframeRef.current?.contentWindow?.postMessage({
            type: 'salespilot-login-result',
            success: false,
            error: 'Please enter a valid access key.'
          }, '*')
          return
        }

        try {
          setAccessKey(key)
          await verifyAccess()
          iframeRef.current?.contentWindow?.postMessage({
            type: 'salespilot-login-result',
            success: true
          }, '*')
          onLogin()
        } catch (err) {
          clearAccessKey()
          iframeRef.current?.contentWindow?.postMessage({
            type: 'salespilot-login-result',
            success: false,
            error: err.response?.status === 401
              ? 'Invalid access key. Please try again.'
              : 'Unable to connect to the backend.'
          }, '*')
        }
      }

      if (event.data?.type === 'salespilot-reset') {
        clearAccessKey()
      }
    }

    window.addEventListener('message', handleMessage)
    return () => window.removeEventListener('message', handleMessage)
  }, [onLogin])

  return (
    <iframe
      ref={iframeRef}
      src="/coastal-login.html"
      title="SalesPilot AI sign in"
      className="fixed inset-0 h-screen w-screen border-0"
    />
  )
}