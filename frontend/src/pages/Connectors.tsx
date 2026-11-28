import { api } from '../api'
import { Badge, btn, useLoad } from './ui'

export default function Connectors() {
  const { data, reload } = useLoad(() => api<any[]>('/connectors'), [], 10000)
  const check = async (id: number) => { await api(`/connectors/${id}/check`, 'POST'); reload() }
  return (
    <div>
      <h2 className="font-semibold mb-2">Connected platforms</h2>
      <table className="w-full bg-white text-sm">
        <thead><tr className="text-left border-b"><th className="p-2">Platform</th><th>Account</th><th>Status</th><th>Reason</th><th>Last checked</th><th /></tr></thead>
        <tbody>{data?.map((c) => (
          <tr key={c.id} className="border-b"><td className="p-2">{c.platform}</td><td>{c.account_label}</td>
            <td><Badge text={c.status} /></td><td>{c.status_reason}</td><td>{c.last_checked_at?.slice(0, 19)}</td>
            <td><button className={btn} onClick={() => check(c.id)}>Re-check</button></td></tr>))}</tbody>
      </table>
    </div>
  )
}
