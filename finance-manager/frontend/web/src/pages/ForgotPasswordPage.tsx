import { zodResolver } from '@hookform/resolvers/zod'
import { Alert, Button, Form, Input, Typography } from 'antd'
import { useState } from 'react'
import { Controller, useForm } from 'react-hook-form'
import { Link } from 'react-router-dom'
import { z } from 'zod'

const schema = z.object({ email: z.string().email('Informe um e-mail válido') })
type FormData = z.infer<typeof schema>

export default function ForgotPasswordPage() {
  const [sent, setSent] = useState(false)
  const { control, handleSubmit, formState: { errors } } = useForm<FormData>({ resolver: zodResolver(schema), defaultValues: { email: '' } })

  return (
    <div className="auth-form">
      <Typography.Title level={2}>Recuperar senha</Typography.Title>
      {sent ? (
        <Alert className="auth-alert" type="success" showIcon title="Se o e-mail estiver cadastrado, enviaremos instruções de recuperação." />
      ) : (
        <form onSubmit={handleSubmit(() => setSent(true))}>
          <Typography.Paragraph type="secondary">Informe o e-mail associado à sua conta.</Typography.Paragraph>
          <Form.Item layout="vertical" colon={false} htmlFor="email" label="E-mail" validateStatus={errors.email ? 'error' : undefined} help={errors.email?.message}>
            <Controller control={control} name="email" render={({ field }) => <Input {...field} id="email" type="email" size="large" autoComplete="email" />} />
          </Form.Item>
          <Button type="primary" htmlType="submit" size="large" block>Enviar instruções</Button>
        </form>
      )}
      <Typography.Paragraph className="auth-footer"><Link to="/login">Voltar ao login</Link></Typography.Paragraph>
    </div>
  )
}
