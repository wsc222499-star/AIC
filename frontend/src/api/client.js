import axios from 'axios'

const client = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

client.interceptors.response.use(
  (response) => response,
  (error) => {
    const payload = error.response?.data
    const message =
      payload?.error?.message ||
      payload?.detail ||
      error.message ||
      '请求失败，请稍后重试'
    return Promise.reject(new Error(message))
  }
)

export const getHealth = () => client.get('/health').then((response) => response.data)

export const getHistory = (params = {}) =>
  client.get('/history', { params }).then((response) => response.data)

export const submitFeedback = (payload) =>
  client.post('/feedback', payload).then((response) => response.data)

export const generateImage = (payload) =>
  client.post('/images/generate', payload, { timeout: 130000 }).then((response) => response.data)

function parseEvent(block) {
  let event = 'message'
  const data = []
  for (const line of block.split('\n')) {
    if (line.startsWith('event:')) event = line.slice(6).trim()
    if (line.startsWith('data:')) data.push(line.slice(5).trim())
  }
  if (!data.length) return null
  return { event, data: JSON.parse(data.join('\n')) }
}

export async function streamConvert(payload, onEvent, signal) {
  const response = await fetch('/api/convert/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    signal
  })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body?.error?.message || body?.detail || `请求失败（${response.status}）`)
  }
  if (!response.body) throw new Error('浏览器不支持流式响应')

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  while (true) {
    const { value, done } = await reader.read()
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done })
    const blocks = buffer.split(/\n\n/)
    buffer = blocks.pop() || ''
    for (const block of blocks) {
      const parsed = parseEvent(block)
      if (parsed) onEvent(parsed)
    }
    if (done) break
  }
  if (buffer.trim()) {
    const parsed = parseEvent(buffer)
    if (parsed) onEvent(parsed)
  }
}
