import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../api'
import { Badge, btn, input, useLoad } from './ui'

const SCOPES: [string, string][] = [
  ['collect_identifiers', 'Collect phone / UPI / account identifiers'],
  ['collect_payment_details', 'Collect payment details (no payments made)'],
  ['collect_links', 'Collect links / websites'],
  ['collect_personal_claims', 'Collect names, locations, claims'],
  ['request_documents', 'Request documents (needs fresh approval)'],
  ['contact_new_accounts', 'Contact new accounts (needs fresh approval)'],
]

export default function CaseDetail() {
  const { id } = useParams()
  const c = useLoad(() => api(`/cases/${id}`), [id])
  const conns = useLoad(() => api<any[]>('/connectors'))
  const engs = useLoad(() => api<any[]>(`/engagements?case_id=${id}`), [id], 5000)
  const [f, setF] = useState({ connector_id: 0, target_identifier: '', objective: '' })
  const [scope, setScope] = useState<Record<string, boolean>>({ collect_identifiers: true, collect_links: true })
  const [err, setErr] = useState('')
  const create = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await api('/engagements', 'POST', { ...f, connector_id: f.connector_id || conns.data?.[0]?.id, case_id: Number(id), scope_json: scope })
      setErr(''); engs.reload()
    } catch (e: any) { setErr(e.message) }
  }
  const approve = async (eid: number) => { await api(`/engagements/${eid}/approve`, 'POST'); engs.reload() }
  if (!c.data) return <p>Loading…</p>
  return (
    <div className="space-y-6">
      <div className="bg-white p-4 rounded shadow text-sm">
        <h2 className="font-semibold text-lg">{c.data.reference}</h2>
        <p>{c.data.crime_category} · {c.data.platform} · {c.data.profile_identifier} {c.data.phone} {c.data.username}</p>
        <p className="text-slate-600">{c.data.background}</p>
      </div>
      <div className="grid md:grid-cols-2 gap-6">
        <section>
          <h3 className="font-semibold mb-2">Engagements</h3>
          {engs.data?.map((e) => (
            <div key={e.id} className="bg-white p-3 rounded shadow mb-2 text-sm">
              <div className="flex gap-2 items-center"><b>{e.target_identifier}</b><Badge text={e.status} />
                {e.status === 'draft' && <button className={btn + ' ml-auto'} onClick={() => approve(e.id)}>Approve</button>}</div>
              <p>{e.objective}</p>
              <p className="text-slate-500">Scope: {Object.entries(e.scope_json).filter(([, v]) => v).map(([k]) => k).join(', ') || 'none'}</p>
            </div>))}
        </section>
        <form onSubmit={create} className="bg-white p-4 rounded shadow space-y-2 text-sm">
          <h3 className="font-semibold">New engagement</h3>
          <label className="block">Connector
            <select className={input} value={f.connector_id} onChange={(e) => setF({ ...f, connector_id: Number(e.target.value) })}>
              {conns.data?.map((x) => <option key={x.id} value={x.id}>{x.platform} {x.account_label} ({x.status})</option>)}
            </select></label>
          <label className="block">Target (Telegram @username or numeric id)
            <input className={input} required value={f.target_identifier} onChange={(e) => setF({ ...f, target_identifier: e.target.value })} /></label>
          <label className="block">Objective
            <textarea className={input} required value={f.objective} onChange={(e) => setF({ ...f, objective: e.target.value })} /></label>
          <fieldset><legend>Permitted scope</legend>
            {SCOPES.map(([k, l]) => (
              <label key={k} className="block"><input type="checkbox" checked={!!scope[k]} onChange={(e) => setScope({ ...scope, [k]: e.target.checked })} /> {l}</label>))}
          </fieldset>
          {err && <p className="text-red-600">{err}</p>}
          <button className={btn}>Create (draft)</button>
        </form>
      </div>
    </div>
  )
}
