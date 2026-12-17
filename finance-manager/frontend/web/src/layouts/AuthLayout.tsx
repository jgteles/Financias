import { Outlet, Link } from 'react-router-dom'

export default function AuthLayout() {
  return (
    <main className="grid min-h-screen bg-mint lg:grid-cols-[1fr_0.88fr]">
      <section className="hidden flex-col justify-between bg-forest p-12 text-white lg:flex">
        <Link to="/" className="text-xl font-bold">Finance Manager</Link>
        <div className="max-w-md">
          <p className="mb-4 text-sm uppercase text-emerald-200">Sua vida financeira, organizada</p>
          <h1 className="text-4xl font-semibold leading-tight">Uma visão clara para decidir melhor.</h1>
        </div>
        <p className="text-sm text-emerald-100">Plataforma em fase fundacional</p>
      </section>
      <section className="flex items-center justify-center px-6 py-10">
        <Outlet />
      </section>
    </main>
  )
}
