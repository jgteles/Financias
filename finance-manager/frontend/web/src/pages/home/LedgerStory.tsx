import { useEffect, useRef, useState } from 'react'
import { brl, useRollingNumber } from './shared'

const rows = [
  { name: 'Salário', account: 'Conta corrente', category: 'Salário', value: 5200 },
  { name: 'Aluguel', account: 'Conta corrente', category: 'Moradia', value: -1450 },
  { name: 'Pix enviado', account: 'Conta corrente', category: 'Entre suas contas', value: -800, own: true },
  { name: 'Pix recebido', account: 'Conta digital', category: 'Entre suas contas', value: 800, own: true },
  { name: 'Mercado Bom Dia', account: 'Cartão', category: 'Mercado', value: -312.4 },
  { name: 'Cantina da Praça', account: 'Cartão', category: 'Restaurante', value: -88 },
]

const steps = [
  { title: 'Junte todas as contas', text: 'Conecte seus bancos e cartões. As movimentações de cada um chegam na mesma lista, da mais recente para a mais antiga.' },
  { title: 'Saiba o que foi cada gasto', text: 'Cada movimentação vem com uma categoria. Se não combinar, troque ou crie a sua, como “Aluguel da casa”. A sincronização não desfaz a sua escolha.' },
  { title: 'Conte só o que é gasto', text: 'Passar dinheiro de uma conta sua para outra não é gastar nem ganhar. Quando as duas estão conectadas, essa transferência sai dos totais.' },
]

const sum = (positive: boolean, withOwn: boolean) =>
  rows.filter((row) => row.value > 0 === positive && (withOwn || !row.own)).reduce((total, row) => total + Math.abs(row.value), 0)

export default function LedgerStory() {
  const [step, setStep] = useState(0)
  const listRef = useRef<HTMLOListElement>(null)
  const income = useRollingNumber(sum(true, step < 2))
  const spending = useRollingNumber(sum(false, step < 2))

  useEffect(() => {
    const items = [...(listRef.current?.children ?? [])]
    const media = window.matchMedia('(max-width: 991px)')
    let observer: IntersectionObserver | undefined
    const watch = () => {
      observer?.disconnect()
      // No celular o painel ocupa a metade de cima, então a linha de troca fica mais embaixo.
      observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => { if (entry.isIntersecting) setStep(items.indexOf(entry.target)) })
      }, { rootMargin: media.matches ? '-78% 0px -22% 0px' : '-50% 0px -50% 0px' })
      items.forEach((item) => observer?.observe(item))
    }
    watch()
    media.addEventListener('change', watch)
    return () => { observer?.disconnect(); media.removeEventListener('change', watch) }
  }, [])

  return (
    <section className="story" id="como-funciona" aria-labelledby="story-title">
      <h2 id="story-title">Do extrato bagunçado ao total que faz sentido</h2>
      <div className="story-body">
        <ol className="story-steps" ref={listRef}>
          {steps.map((item, index) => (
            <li key={item.title} className={index === step ? 'is-current' : undefined}>
              <h3>{item.title}</h3>
              <p>{item.text}</p>
            </li>
          ))}
        </ol>
        <div className="story-stage">
          <div className={`ledger is-step-${step}`} role="img" aria-label="Exemplo de extrato com valores fictícios: sem as transferências entre contas próprias, as entradas passam de R$ 6.000,00 para R$ 5.200,00 e os gastos de R$ 2.650,40 para R$ 1.850,40.">
            <ul>
              {rows.map((row) => (
                <li key={row.name} className={row.own ? 'is-own' : undefined}>
                  <span className="ledger-name">{row.name}</span>
                  <span className="ledger-tags"><span className="ledger-account">{row.account}</span><span className="ledger-category">{row.category}</span></span>
                  <strong className={row.value > 0 ? 'is-income' : undefined}>{brl(row.value, 2)}</strong>
                </li>
              ))}
            </ul>
            <dl>
              <div><dt>Entradas</dt><dd>{brl(income, 2)}<span className="ledger-bar is-income"><i style={{ transform: `scaleX(${income / 6000})` }} /></span></dd></div>
              <div><dt>Gastos</dt><dd>{brl(spending, 2)}<span className="ledger-bar"><i style={{ transform: `scaleX(${spending / 6000})` }} /></span></dd></div>
            </dl>
          </div>
          <p className="story-note">Extrato fictício</p>
        </div>
      </div>
    </section>
  )
}
