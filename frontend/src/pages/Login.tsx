import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, auth } from '../api'
import { btn, input } from './ui'

export default function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [err, setErr] = useState('')
  const nav = useNavigate()
  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const r = await api('/auth/login', 'POST', { email, password })
      auth.set(r.token, r.email)
      nav('/cases')
    } catch (e: any) { setErr(e.message) }
  }
  return (
    <form onSubmit={submit} className="max-w-sm mx-auto mt-24 bg-white p-6 rounded shadow space-y-3">
      <h1 className="text-xl font-semibold">Sign in</h1>
      <input className={input} placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
      <input className={input} type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} />
      {err && <p className="text-red-600 text-sm">{err}</p>}
      <button className={btn}>Login</button>
    </form>
  )
}
