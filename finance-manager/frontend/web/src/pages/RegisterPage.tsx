import { zodResolver } from '@hookform/resolvers/zod'
import { Alert, Button, Form, Input, Typography } from 'antd'
import { useState } from 'react'
import { Controller, useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router-dom'
import { z } from 'zod'
import { useAuth } from '../contexts/AuthContext'

const schema = z.object({
  username: z.string().min(2, 'Informe seu nome de usuário'),
  email: z.string().email('Informe um e-mail válido'),
  password: z.string().min(8, 'Use pelo menos 8 caracteres'),
})
type FormData = z.infer<typeof schema>

export default function RegisterPage() {
  const { register: registerUser } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const { control, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormData>({ resolver: zodResolver(schema), defaultValues: { username: '', email: '', password: '' } })

  const submit = async (data: FormData) => {
    setError('')
    try { await registerUser(data); navigate('/dashboard') } catch (err: unknown) {
      const response = err as { response?: { data?: { error?: { message?: string } } } }
      setError(response.response?.data?.error?.message || 'Não foi possível cadastrar.')
    }
  }

  return (
    <form onSubmit={handleSubmit(submit)} className="auth-form">
      <Typography.Title level={2}>Crie sua conta</Typography.Title>
      <Typography.Paragraph type="secondary">Comece a organizar suas finanças em um único lugar.</Typography.Paragraph>
      {error && <Alert className="auth-alert" type="error" showIcon title={error} />}
      <Form.Item layout="vertical" colon={false} htmlFor="username" label="Nome de usuário" validateStatus={errors.username ? 'error' : undefined} help={errors.username?.message}>
        <Controller control={control} name="username" render={({ field }) => <Input {...field} id="username" size="large" autoComplete="username" />} />
      </Form.Item>
      <Form.Item layout="vertical" colon={false} htmlFor="email" label="E-mail" validateStatus={errors.email ? 'error' : undefined} help={errors.email?.message}>
        <Controller control={control} name="email" render={({ field }) => <Input {...field} id="email" type="email" size="large" autoComplete="email" />} />
      </Form.Item>
      <Form.Item layout="vertical" colon={false} htmlFor="password" label="Senha" validateStatus={errors.password ? 'error' : undefined} help={errors.password?.message}>
        <Controller control={control} name="password" render={({ field }) => <Input.Password {...field} id="password" size="large" autoComplete="new-password" />} />
      </Form.Item>
      <Button type="primary" htmlType="submit" size="large" block loading={isSubmitting}>Criar conta</Button>
      <Typography.Paragraph className="auth-footer" type="secondary">Já possui conta? <Link to="/login">Entrar</Link></Typography.Paragraph>
    </form>
  )
}
