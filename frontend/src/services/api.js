import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  timeout: 120000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Keep the manually entered demo access key in memory.
let accessKey = ''

export const setAccessKey = (key) => {
  accessKey = key.trim()
}

export const clearAccessKey = () => {
  accessKey = ''
}

api.interceptors.request.use((config) => {
  if (accessKey) {
    config.headers['X-API-Key'] = accessKey
  }

  return config
})

// Backend health
export const getHealth = async () =>
  (await api.get('/health')).data

// Verify admin access
export const verifyAccess = async () =>
  (await api.get('/leads?limit=1')).data

// Lead management
export const getLeads = async () =>
  (await api.get('/leads')).data

export const createLead = async (payload) =>
  (await api.post('/leads', payload)).data

export const getLead = async (leadId) =>
  (await api.get(`/leads/${leadId}`)).data

// Autonomous AI agent
export const sendMessage = async (leadId, message) =>
  (await api.post('/chat', {
    lead_id: leadId,
    message,
  })).data

export const getConversations = async (leadId) =>
  (await api.get(`/conversations/${leadId}`)).data

export const optOut = async (leadId) =>
  (await api.post('/opt-out', {
    lead_id: leadId,
  })).data

// Dashboard analytics
export const getAnalytics = async (includeTest = true) =>
  (await api.get('/analytics', {
    params: { include_test: includeTest },
  })).data

// Business knowledge
export const getServices = async () =>
  (await api.get('/services')).data

// Appointments
export const getAppointments = async () =>
  (await api.get('/appointments')).data

// Follow-ups
export const getFollowUps = async () =>
  (await api.get('/follow-ups')).data

export const processFollowUps = async () =>
  (await api.post('/follow-ups/process')).data

// Human escalations
export const getEscalations = async () =>
  (await api.get('/escalations')).data

// AI performance
export const getLogs = async () =>
  (await api.get('/logs')).data

// Management reports
export const getReports = async () =>
  (await api.get('/reports')).data

export const generateReport = async () =>
  (await api.post('/reports/generate')).data

export const deliverReport = async () =>
  (await api.post('/reports/deliver')).data

export default api