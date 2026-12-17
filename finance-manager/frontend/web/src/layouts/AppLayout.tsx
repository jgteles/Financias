import { LayoutDashboard, LogOut, Menu, WalletCards } from 'lucide-react'
import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

export default function AppLayout() {
  const { user, logout } = useAuth()
  const [open, setOpen] = useState(false)

  const handleLogout = async () => { await logout(); window.location.assign('/login') }

  return (
    <div className="min-h-screen bg-[#f3f6f4] text-ink">
      <aside className={`fixed inset-y-0 left-0 z-30 w-64 bg-forest text-white transition-transform lg:translate-x-0 ${open ? 'translate-x-0' : '-translate-x-full'}`}>
        <div className="flex h-20 items-center px-6 text-lg font-bold">Finance Manager</div>
        <nav className="space-y-1 px-3">
          <NavLink to="/dashboard" className={({ isActive }) => `flex items-center gap-3 px-3 py-3 text-sm ${isActive ? 'bg-white/10' : 'text-emerald-100 hover:bg-white/5'}`}><LayoutDashboard size={18} />Visão geral</NavLink>
          <span className="flex items-center gap-3 px-3 py-3 text-sm text-emerald-200/60"><WalletCards size={18} />Contas <span className="ml-auto text-[10px] uppercase">Em breve</span></span>
        </nav>
        <button onClick={handleLogout} className="absolute bottom-5 left-3 right-3 flex items-center gap-3 px-3 py-3 text-sm text-emerald-100 hover:bg-white/5"><LogOut size={18} />Sair</button>
      </aside>
      {open && <button aria-label="Fechar menu" className="fixed inset-0 z-20 bg-black/30 lg:hidden" onClick={() => setOpen(false)} />}
      <div className="lg:pl-64">
        <header className="flex h-20 items-center justify-between border-b border-slate-200 bg-white px-5 lg:px-8">
          <button aria-label="Abrir menu" className="border border-slate-200 p-2 lg:hidden" onClick={() => setOpen(true)}><Menu size={20} /></button>
          <div />
          <div className="text-right"><p className="text-sm font-semibold">{user?.first_name || user?.username || 'Usuário'}</p><p className="text-xs text-slate-500">{user?.email}</p></div>
        </header>
        <Outlet />
      </div>
    </div>
  )
}
