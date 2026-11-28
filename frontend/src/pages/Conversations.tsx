import { Link } from 'react-router-dom'
import { api } from '../api'
import { Badge, useLoad } from './ui'

export default function Conversations() {
  const { data } = useLoad(() => api<any[]>('/conversations'), [], 5000)
  return (
    <div>
      <h2 className="font-semibold mb-2">Conversations</h2>
      <table className="w-full bg-white text-sm">
        <thead><tr className="text-left border-b"><th className="p-2">Case</th><th>Platform</th><th>Target</th><th>Status</th></tr></thead>
        <tbody>{data?.map((c) => (
          <tr key={c.id} className="border-b"><td className="p-2"><Link className="text-blue-700 underline" to={`/conversations/${c.id}`}>{c.case_reference}</Link></td>
            <td>{c.platform}</td><td>{c.target}</td><td><Badge text={c.status} /></td></tr>))}</tbody>
      </table>
      {data?.length === 0 && <p className="text-slate-500 mt-2">No conversations yet. Approve an engagement, then have the target message the bot.</p>}
    </div>
  )
}
