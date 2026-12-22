import { EditOutlined } from '@ant-design/icons'
import { Select } from 'antd'
import { useState } from 'react'
import type { BankTransaction } from '../types/financial'
import { categoryLabel, transactionCategory } from '../utils/categories'

const MAX_LENGTH = 60

type Props = {
  transaction: BankTransaction
  categories: string[]
  saving: boolean
  onChange: (category: string) => void
}

/** Mostra a categoria e, ao clicar, deixa escolher outra ou criar uma nova. */
export default function CategoryPicker({ transaction, categories, saving, onChange }: Props) {
  const [editing, setEditing] = useState(false)
  const [search, setSearch] = useState('')
  const current = transactionCategory(transaction)

  const close = () => { setEditing(false); setSearch('') }

  if (!editing) {
    return (
      <button
        type="button" className="category-picker" disabled={saving} onClick={() => setEditing(true)}
        aria-label={`Mudar categoria de ${transaction.description || 'movimentação'}. Atual: ${current}`}
      >
        <span>{saving ? 'Salvando…' : current}</span><EditOutlined aria-hidden="true" />
      </button>
    )
  }

  const typed = search.trim()
  const isNew = typed && !categories.some((name) => name.toLocaleLowerCase('pt-BR') === typed.toLocaleLowerCase('pt-BR'))
  const options = categories.map((name) => ({ value: name, label: name }))
  if (isNew) options.unshift({ value: typed, label: `Criar “${typed}”` })
  // Valor vazio desfaz a escolha e volta para a categoria enviada pelo banco.
  if (transaction.custom_category && !typed) options.unshift({ value: '', label: `Voltar para a do banco (${categoryLabel(transaction.category)})` })

  return (
    <Select
      className="category-picker-select" size="small" autoFocus defaultOpen value={current} options={options}
      aria-label="Categoria" popupMatchSelectWidth={260} notFoundContent="Nenhuma categoria"
      showSearch={{ searchValue: search, onSearch: (text) => setSearch(text.slice(0, MAX_LENGTH)), optionFilterProp: 'label' }}
      onChange={(value) => { close(); if (value !== current) onChange(value) }}
      onOpenChange={(open) => { if (!open) close() }}
    />
  )
}
