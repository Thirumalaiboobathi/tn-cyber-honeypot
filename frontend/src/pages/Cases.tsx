import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { btn, input, useLoad } from './ui'

const empty: Record<string, string> = { reference: '', crime_category: '', platform: 'telegram', profile_identifier: '',
  phone: '', username: '', website_url: '', background: '', previous_refs: '' }
const labels: Record<string, string> = { reference: 'Case / complaint reference', crime_category: 'Suspected cybercrime category',
  platform: 'Platform', profile_identifier: 'Profile / messaging identifier', phone: 'Phone number', username: 'Username / handle',
  website_url: 'Website URL', background: 'Background information', previous_refs: 'Previous complaint / intelligence refs' }

export default function Cases() {
  const { data, reload } = useLoad(() => api<any[]>('/cases'))
  const [f, setF] = useState<Record<string, string>>(empty)
  const [err, setErr] = useState('')
  const create = async (e: React.FormEvent) => {
    e.preventDefault()
    try { await api('/cases', 'POST', f); setF(empty); setErr(''); reload() } catch (e: any) { setErr(e.message) }
  }
  return (
    <div className="grid md:grid-cols-2 gap-6">
      <section>
        <h2 className="font-semibold mb-2">Cases</h2>
        <table className="w-full bg-white text-sm">
          <thead><tr className="text-left border-b"><th className="p-2">Reference</th><th>Category</th><th>Platform</th></tr></thead>
          <tbody>{data?.map((c) => (
            <tr key={c.id} className="border-b"><td className="p-2"><Link className="text-blue-700 underline" to={`/cases/${c.id}`}>{c.reference}</Link></td>
              <td>{c.crime_category}</td><td>{c.platform}</td></tr>))}</tbody>
        </table>
      </section>
      <form onSubmit={create} className="bg-white p-4 rounded shadow space-y-2">
        <h2 className="font-semibold">New case</h2>
        {Object.keys(empty).map((k) => (
          <label key={k} className="block text-sm">{labels[k]}
            {k === 'background' || k === 'previous_refs'
              ? <textarea className={input} value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} />
              : <input className={input} required={k === 'reference'} value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} />}
          </label>))}
        {err && <p className="text-red-600 text-sm">{err}</p>}
        <button className={btn}>Create case</button>
      </form>
    </div>
  )
}
