import { CircleDollarSign, Landmark, ReceiptText, Wallet } from 'lucide-react'

const indicators = [
  { label: 'Saldo consolidado', value: '—', detail: 'Nenhuma conta conectada', icon: Wallet },
  { label: 'Entradas', value: '—', detail: 'Indicador demonstrativo', icon: CircleDollarSign },
  { label: 'Saídas', value: '—', detail: 'Indicador demonstrativo', icon: ReceiptText },
]

export default function DashboardPage() {
  return (
    <main className="mx-auto max-w-6xl p-5 lg:p-8">
      <div className="mb-8"><p className="mb-1 text-sm text-slate-500">Visão geral</p><h1 className="text-2xl font-semibold">Seu dashboard</h1></div>
      <section className="grid gap-4 md:grid-cols-3">
        {indicators.map(({ label, value, detail, icon: Icon }) => (
          <article key={label} className="border border-slate-200 bg-white p-5">
            <div className="mb-8 flex items-center justify-between"><p className="text-sm text-slate-600">{label}</p><Icon size={19} className="text-forest" /></div>
            <p className="text-3xl font-semibold text-ink">{value}</p>
            <p className="mt-2 text-xs text-slate-500">{detail}</p>
          </article>
        ))}
      </section>
      <section className="mt-6 border border-slate-200 bg-white p-6">
        <h2 className="text-base font-semibold">Movimentações recentes</h2>
        <div className="mt-6 flex min-h-48 flex-col items-center justify-center border border-dashed border-slate-300 text-center">
          <Landmark size={28} className="mb-3 text-slate-400" />
          <p className="font-medium">Nenhuma movimentação disponível</p>
          <p className="mt-1 max-w-sm text-sm text-slate-500">Contas bancárias e transações serão exibidas aqui após a implementação das próximas fases.</p>
        </div>
      </section>
    </main>
  )
}
