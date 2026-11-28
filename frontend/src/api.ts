const BASE = (import.meta.env.VITE_API_URL as string) || 'http://localhost:8000'

export const auth = {
  get token() { return localStorage.getItem('token') },
  set(t: string, email: string) { localStorage.setItem('token', t); localStorage.setItem('email', email) },
  clear() { localStorage.removeItem('token'); localStorage.removeItem('email') },
  get email() { return localStorage.getItem('email') || '' },
}

export async function api<T = any>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const r = await fetch(BASE + path, {
    method,
    headers: { 'content-type': 'application/json', ...(auth.token ? { authorization: `Bearer ${auth.token}` } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  })
  if (r.status === 401 && path !== '/auth/login') { auth.clear(); location.href = '/login' }
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText)
  return r.json()
}
