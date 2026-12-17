import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router-dom'
import { z } from 'zod'
import { useAuth } from '../contexts/AuthContext'

const schema = z.object({ email: z.string().email('Informe um e-mail válido'), password: z.string().min(1, 'Informe sua senha') })
type FormData = z.infer<typeof schema>

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema) })

  const submit = async (data: FormData) => {
    setError('')
    try { await login(data.email, data.password); navigate('/dashboard') } catch (err: unknown) {
      const response = err as { response?: { data?: { error?: { message?: string } } } }
      setError(response.response?.data?.error?.message || 'Não foi possível entrar.')
    }
  }

  return (
    <form onSubmit={handleSubmit(submit)} className="w-full max-w-md">
      <h1 className="mb-2 text-3xl font-semibold text-ink">Acesse sua conta</h1>
      <p className="mb-8 text-sm text-slate-600">Use o e-mail cadastrado para continuar.</p>
      {error && <div role="alert" className="mb-5 border-l-4 border-coral bg-white px-4 py-3 text-sm text-red-700">{error}</div>}
      <label className="block text-sm font-medium text-ink">E-mail<input {...register('email')} type="email" className="mt-2 w-full border border-slate-300 bg-white px-4 py-3 outline-none focus:border-forest" /></label>
      {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
      <label className="mt-5 block text-sm font-medium text-ink">Senha<input {...register('password')} type="password" className="mt-2 w-full border border-slate-300 bg-white px-4 py-3 outline-none focus:border-forest" /></label>
      {errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}
      <div className="mt-3 text-right"><Link to="/recuperar-senha" className="text-sm text-forest underline">Esqueci minha senha</Link></div>
      <button disabled={isSubmitting} className="mt-6 w-full bg-forest px-4 py-3 font-semibold text-white hover:bg-[#245648] disabled:opacity-60">{isSubmitting ? 'Entrando...' : 'Entrar'}</button>
      <p className="mt-6 text-center text-sm text-slate-600">Novo por aqui? <Link to="/cadastro" className="font-semibold text-forest">Criar conta</Link></p>
    </form>
  )
}
