import { useParams } from 'react-router-dom'
import { api } from '../api'
import { Badge, useLoad } from './ui'

export default function ConversationView() {
  const { id } = useParams()
  const { data } = useLoad(() => api(`/conversations/${id}`), [id], 3000)
  if (!data) return <p>Loading…</p>
  return (
    <div className="max-w-2xl">
      <h2 className="font-semibold mb-2">Conversation #{data.id} · {data.platform} <Badge text={data.status} /></h2>
      <div className="space-y-2">
        {data.messages.map((m: any) => (
          <div key={m.id} className={`p-2 rounded text-sm max-w-md ${m.direction === 'in' ? 'bg-white' : 'bg-blue-100 ml-auto'}`}>
            <div className="text-xs text-slate-500">{m.author} · {(m.sent_at || m.received_at).slice(0, 19)} · {m.delivery_status}</div>
            <div>{m.text}</div>
            {m.attachments_json.length > 0 && <div className="text-xs text-slate-500">attachments: {m.attachments_json.map((a: any) => a.type).join(', ')}</div>}
          </div>))}
      </div>
    </div>
  )
}
