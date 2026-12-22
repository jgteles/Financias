import { zodResolver } from '@hookform/resolvers/zod'
import { Alert, Button, Form, Input, Typography } from 'antd'
import { useState } from 'react'
import { Controller, useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router-dom'
import { z } from 'zod'
import { useAuth } from '../contexts/AuthContext'

const schema = z.object({ email: z.string().email('Informe um e-mail válido'), password: z.string().min(1, 'Informe sua senha') })
type FormData = z.infer<typeof schema>

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const { control, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema), defaultValues: { email: '', password: '' } })

  const submit = async (data: FormData) => {
    setError('')
    try { await login(data.email, data.password); navigate('/dashboard') } catch (err: unknown) {
      const response = err as { response?: { data?: { error?: { message?: string } } } }
      setError(response.response?.data?.error?.message || 'Não foi possível entrar.')
    }
  }

  return (
    <form onSubmit={handleSubmit(submit)} className="auth-form">
      <Typography.Title level={2}>Acesse sua conta</Typography.Title>
      <Typography.Paragraph type="secondary">Use o e-mail cadastrado para continuar.</Typography.Paragraph>
      {error && <Alert className="auth-alert" type="error" showIcon title={error} />}
      <Form.Item layout="vertical" colon={false} htmlFor="email" label="E-mail" validateStatus={errors.email ? 'error' : undefined} help={errors.email?.message}>
        <Controller control={control} name="email" render={({ field }) => <Input {...field} id="email" type="email" size="large" autoComplete="email" />} />
      </Form.Item>
      <Form.Item layout="vertical" colon={false} htmlFor="password" label="Senha" validateStatus={errors.password ? 'error' : undefined} help={errors.password?.message}>
        <Controller control={control} name="password" render={({ field }) => <Input.Password {...field} id="password" size="large" autoComplete="current-password" />} />
      </Form.Item>
      <div className="auth-forgot-link"><Link to="/recuperar-senha">Esqueci minha senha</Link></div>
      <Button type="primary" htmlType="submit" size="large" block loading={isSubmitting}>Entrar</Button>
      <Typography.Paragraph className="auth-footer" type="secondary">Novo por aqui? <Link to="/cadastro">Criar conta</Link></Typography.Paragraph>
    </form>
  )
}
