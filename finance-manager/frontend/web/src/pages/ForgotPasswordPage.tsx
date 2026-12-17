import { zodResolver } from '@hookform/resolvers/zod'
import { Alert, Button, Form, Input, Typography } from 'antd'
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
    <div className="auth-form">
      <Typography.Title level={2}>Recuperar senha</Typography.Title>
      {sent ? (
        <Alert className="auth-alert" type="success" showIcon message="Se o e-mail estiver cadastrado, enviaremos instruções de recuperação." />
      ) : (
        <form onSubmit={handleSubmit(() => setSent(true))}>
          <Typography.Paragraph type="secondary">Informe o e-mail associado à sua conta.</Typography.Paragraph>
          <Form.Item label="E-mail" validateStatus={errors.email ? 'error' : undefined} help={errors.email?.message}>
            <Input {...register('email')} type="email" size="large" autoComplete="email" />
          </Form.Item>
          <Button type="primary" htmlType="submit" size="large" block>Enviar instruções</Button>
        </form>
      )}
      <Typography.Paragraph className="auth-footer"><Link to="/login">Voltar ao login</Link></Typography.Paragraph>
    </div>
  )
}
