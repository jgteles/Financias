import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link } from 'react-router-dom'
import { z } from 'zod'

const schema = z.object({ email: z.string().email('Informe um e-mail válido') })
type FormData = z.infer<typeof schema>

export default function ForgotPasswordPage() {
  const [sent, setSent] = useState(false)
  const { register, handleSubmit, formState: { errors } } = useForm<FormData>({ resolver: zodResolver(schema) })

  return (
    <div className="w-full max-w-md">
      <h1 className="mb-2 text-3xl font-semibold text-ink">Recuperar senha</h1>
      {sent ? (
        <div className="mt-6 border-l-4 border-forest bg-white px-5 py-4 text-sm text-slate-700">Se o e-mail estiver cadastrado, enviaremos instruções de recuperação.</div>
      ) : (
        <form onSubmit={handleSubmit(() => setSent(true))}>
          <p className="mb-8 text-sm text-slate-600">Informe o e-mail associado à sua conta.</p>
          <label className="block text-sm font-medium text-ink">E-mail<input {...register('email')} type="email" className="mt-2 w-full border border-slate-300 bg-white px-4 py-3 outline-none focus:border-forest" /></label>
          {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
          <button className="mt-6 w-full bg-forest px-4 py-3 font-semibold text-white">Enviar instruções</button>
        </form>
      )}
      <p className="mt-6 text-center text-sm"><Link to="/login" className="font-semibold text-forest">Voltar ao login</Link></p>
    </div>
  )
}
