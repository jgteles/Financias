import { InboxOutlined } from '@ant-design/icons'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Alert, Button, Modal, Select, Space, Table, Tag, Typography, Upload } from 'antd'
import { isAxiosError } from 'axios'
import { useState } from 'react'
import api from '../services/api'
import type { B3ImportResult } from '../types/investments'

const quantity = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 6 })
const currency = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })
const units = (value: string | null) => (value === null ? '—' : quantity.format(Number(value)))
const day = (value: string | null) => (value ? value.split('-').reverse().join('/') : '—')

function errorMessage(error: unknown) {
  const body = isAxiosError(error) ? error.response?.data?.error : null
  return body?.details?.file?.[0] || body?.message || 'Não foi possível ler o arquivo. Tente novamente.'
}

type Props = {
  open: boolean
  onClose: () => void
  connections: { value: number; label: string }[]
}

export default function B3ImportModal({ open, onClose, connections }: Props) {
  const queryClient = useQueryClient()
  const [file, setFile] = useState<File | null>(null)
  const [chosen, setChosen] = useState<number | null>(null)
  const [brokers, setBrokers] = useState<string[]>([])
  const connection = chosen ?? (connections.length === 1 ? connections[0].value : null)

  const send = useMutation({
    mutationFn: (input: { file: File; connection: number; brokers: string[]; confirm: boolean }) => {
      const form = new FormData()
      form.append('file', input.file)
      form.append('connection', String(input.connection))
      form.append('confirm', String(input.confirm))
      input.brokers.forEach((item) => form.append('institutions', item))
      return api.post<B3ImportResult>('/investments/import/b3/', form, { headers: { 'Content-Type': 'multipart/form-data' } })
        .then((response) => response.data)
    },
    onSuccess: (data) => { if (data.confirmed) void queryClient.invalidateQueries({ queryKey: ['investments'] }) },
  })
  const result = send.data
  const done = result?.confirmed

  const submit = (confirm: boolean, nextFile = file, nextConnection = connection, nextBrokers = brokers) => {
    if (nextFile && nextConnection) send.mutate({ file: nextFile, connection: nextConnection, brokers: nextBrokers, confirm })
  }
  const pick = (next: File | null) => {
    setFile(next)
    setBrokers([])
    send.reset()
    submit(false, next, connection, [])
  }
  const close = () => {
    if (send.isPending) return
    pick(null)
    setChosen(null)
    onClose()
  }

  return (
    <Modal
      open={open} onCancel={close} width={820} title="Importar extrato da B3"
      footer={done ? [
        <Button key="more" onClick={() => pick(null)}>Importar outro arquivo</Button>,
        <Button key="close" type="primary" onClick={close}>Concluir</Button>,
      ] : [
        <Button key="cancel" onClick={close} disabled={send.isPending}>Cancelar</Button>,
        <Button key="import" type="primary" loading={send.isPending} disabled={!result?.imported} onClick={() => submit(true)}>
          {result?.imported ? `Importar ${result.imported} ${result.imported === 1 ? 'lançamento' : 'lançamentos'}` : 'Importar'}
        </Button>,
      ]}
    >
      <Space orientation="vertical" size="middle" className="b3-import">
        {!done && (
          <>
            <Typography.Text type="secondary">
              Na Área do Investidor da B3, baixe em Excel os extratos de <strong>Negociação</strong> (compras e vendas) e
              de <strong>Movimentação</strong> (bonificações, desdobros e proventos). Envie um de cada vez, começando pelo de Negociação.
            </Typography.Text>
            {connections.length > 1 && (
              <Select
                aria-label="Conta que receberá o histórico" placeholder="Conta que receberá o histórico" className="b3-import-field"
                value={connection} options={connections} disabled={send.isPending}
                onChange={(value) => { setChosen(value); setBrokers([]); submit(false, file, value, []) }}
              />
            )}
            <Upload.Dragger
              accept=".xlsx" maxCount={1} disabled={send.isPending || !connection}
              fileList={file ? [{ uid: 'b3', name: file.name }] : []}
              beforeUpload={(next) => { pick(next); return false }}
              onRemove={() => pick(null)}
            >
              <p className="ant-upload-drag-icon"><InboxOutlined /></p>
              <p className="ant-upload-text">Clique ou arraste a planilha .xlsx</p>
              <p className="ant-upload-hint">Você confere o resultado antes de gravar</p>
            </Upload.Dragger>
          </>
        )}
        {send.isError && <Alert type="error" showIcon title={errorMessage(send.error)} />}
        {result && <Result result={result} />}
        {result && !done && (result.institutions.length > 1 || brokers.length > 0) && (
          <Select
            mode="multiple" aria-label="Corretoras a importar" placeholder="Todas as corretoras do extrato" className="b3-import-field"
            value={brokers} options={result.institutions.map((value) => ({ value, label: value }))} disabled={send.isPending}
            onChange={(value) => { setBrokers(value); submit(false, file, connection, value) }}
          />
        )}
      </Space>
    </Modal>
  )
}

function Result({ result }: { result: B3ImportResult }) {
  const source = result.kind === 'trades' ? 'Negociação' : 'Movimentação'
  const title = result.confirmed
    ? `${result.imported} ${result.imported === 1 ? 'lançamento importado' : 'lançamentos importados'}`
    : result.imported ? `Extrato de ${source} lido. Confira antes de importar.` : `Extrato de ${source} lido. Não há nada novo para importar.`
  const notes = [
    ...result.divergences.map((item) =>
      `${item.code} em ${day(item.date)}: ${item.type === 'buy' ? 'compra' : 'venda'} de ${units(item.b3_quantity)} na B3 e ${units(item.pluggy_quantity)} na Pluggy. Mantivemos a Pluggy.`),
    ...(result.unmatched.length ? [`Fora da sua carteira atual, não importados: ${result.unmatched.join(', ')}.`] : []),
    ...result.ignored.map((item) => `${item.label}: ${item.count} ${item.count === 1 ? 'linha não importada' : 'linhas não importadas'}.`),
  ]
  return (
    <>
      <Alert
        type={result.confirmed ? 'success' : 'info'} showIcon title={title}
        description={result.start_date ? `Período do extrato: ${day(result.start_date)} a ${day(result.end_date)}` : undefined}
      />
      {result.assets.length > 0 && (
        <Table
          size="small" rowKey="code" dataSource={result.assets} scroll={{ x: 640 }} pagination={{ pageSize: 8, hideOnSinglePage: true }}
          columns={[
            { title: 'Ativo', dataIndex: 'code' },
            { title: 'Novos', dataIndex: 'imported', align: 'right' },
            { title: 'Posição', dataIndex: 'position', align: 'right', render: units },
            { title: 'Explicado', dataIndex: 'explained_quantity', align: 'right', render: units },
            { title: 'Valor investido', dataIndex: 'net_invested', align: 'right', render: (value: string | null) => (value === null ? '—' : currency.format(Number(value))) },
            {
              title: 'Histórico', dataIndex: 'complete',
              render: (complete: boolean, item) => item.kept_original ? <Tag>Já estava completo</Tag>
                : complete ? <Tag color="success">Completo</Tag> : <Tag color="warning">Ainda incompleto</Tag>,
            },
          ]}
        />
      )}
      {notes.length > 0 && (
        <Alert type="warning" showIcon title="O que ficou de fora" description={<ul className="quality-list b3-import-notes">{notes.map((item) => <li key={item}>{item}</li>)}</ul>} />
      )}
    </>
  )
}
