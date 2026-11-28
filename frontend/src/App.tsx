import { Link, Navigate, Route, Routes, useNavigate } from 'react-router-dom'
import { auth } from './api'
import Login from './pages/Login'
import Cases from './pages/Cases'
import CaseDetail from './pages/CaseDetail'
import Connectors from './pages/Connectors'
import Conversations from './pages/Conversations'
import ConversationView from './pages/ConversationView'

function Layout({ children }: { children: React.ReactNode }) {
  const nav = useNavigate()
  return (
    <div>
      <header className="bg-slate-900 text-white px-6 py-3 flex gap-6 items-center">
        <b>Honeypot Console</b>
        <Link to="/cases">Cases</Link>
        <Link to="/conversations">Conversations</Link>
        <Link to="/connectors">Connectors</Link>
        <span className="ml-auto text-sm text-slate-300">{auth.email}</span>
        <button className="text-sm underline" onClick={() => { auth.clear(); nav('/login') }}>Logout</button>
      </header>
      <main className="p-6 max-w-6xl mx-auto">{children}</main>
    </div>
  )
}

function Private({ children }: { children: React.ReactNode }) {
  return auth.token ? <Layout>{children}</Layout> : <Navigate to="/login" />
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/cases" element={<Private><Cases /></Private>} />
      <Route path="/cases/:id" element={<Private><CaseDetail /></Private>} />
      <Route path="/connectors" element={<Private><Connectors /></Private>} />
      <Route path="/conversations" element={<Private><Conversations /></Private>} />
      <Route path="/conversations/:id" element={<Private><ConversationView /></Private>} />
      <Route path="*" element={<Navigate to="/cases" />} />
    </Routes>
  )
}
