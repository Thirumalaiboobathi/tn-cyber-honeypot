import { useEffect, useState } from 'react'

export const input = 'border rounded px-2 py-1 w-full bg-white'
export const btn = 'bg-slate-900 text-white rounded px-3 py-1 text-sm disabled:opacity-50'

export function useLoad<T>(fn: () => Promise<T>, deps: unknown[] = [], pollMs = 0) {
  const [data, setData] = useState<T | null>(null)
  const [err, setErr] = useState('')
  const load = () => fn().then(setData).catch((e) => setErr(e.message))
  useEffect(() => {
    load()
    if (!pollMs) return
    const t = setInterval(load, pollMs)
    return () => clearInterval(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
  return { data, err, reload: load }
}

const colors: Record<string, string> = {
  Connected: 'bg-green-100 text-green-800', Restricted: 'bg-amber-100 text-amber-800',
  'Pending Approval': 'bg-amber-100 text-amber-800', Error: 'bg-red-100 text-red-800',
}
export const Badge = ({ text }: { text: string }) => (
  <span className={`px-2 py-0.5 rounded text-xs ${colors[text] || 'bg-slate-200 text-slate-800'}`}>{text}</span>
)
