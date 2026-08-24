const BASE = '/api'

async function request(path, options = {}) {
  const resp = await fetch(BASE + path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!resp.ok) {
    const body = await resp.json().catch(() => ({}))
    throw new Error(body.detail || `请求失败 (${resp.status})`)
  }
  return resp.json()
}

export const api = {
  health: () => request('/health'),
  meta: () => request('/meta'),
  items: (params = {}) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, v)
    })
    return request(`/items?${qs.toString()}`)
  },
  item: (id) => request(`/items/${id}`),
  ask: (id, question, history = []) =>
    request(`/items/${id}/ask`, {
      method: 'POST',
      body: JSON.stringify({ question, history }),
    }),
  markNotifRead: () =>
    request('/notifications/read', { method: 'POST', body: '{}' }),
  collect: () =>
    request('/admin/collect', { method: 'POST', body: '{}' }),
}
