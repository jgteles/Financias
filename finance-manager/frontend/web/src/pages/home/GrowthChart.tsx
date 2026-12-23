import { useState } from 'react'
import { brl, useSeen } from './shared'

/** Carteira fictícia: R$ 12.000 no início e R$ 600 por mês, com meses bons e ruins. */
const returns = [0, 1.1, 0.8, -0.9, 1.4, 0.9, 1.6, -1.8, 0.4, 1.7, 1.2, 0.7, -0.6, 1.5, 1.9, 0.8, -2.1, 1.3, 1.8, 1.1, 0.6, 2.0, 1.4, 1.2, 1.7]
const START = 12000
const MONTHLY = 600
const invested = returns.map((_, month) => START + month * MONTHLY)
const worth = returns.reduce<number[]>((list, rate, month) => [...list, month ? (list[month - 1] + MONTHLY) * (1 + rate / 100) : START], [])

const W = 1000
const H = 360
const last = returns.length - 1
const top = Math.max(...worth) * 1.04
const bottom = START * 0.86
const x = (month: number) => (month / last) * W
const y = (value: number) => H - ((value - bottom) / (top - bottom)) * H
const line = (values: number[]) => values.map((value, month) => `${month ? 'L' : 'M'}${x(month).toFixed(1)} ${y(value).toFixed(1)}`).join('')

export default function GrowthChart() {
  const { ref, seen } = useSeen<HTMLDivElement>()
  const [month, setMonth] = useState(last)
  const gain = worth[month] - invested[month]
  const label = month === 0 ? 'No início' : month === 1 ? 'Depois de 1 mês' : `Depois de ${month} meses`

  return (
    <div ref={ref} className={`growth${seen ? ' is-seen' : ''}`}>
      <dl className="growth-values">
        <div><dt>Patrimônio</dt><dd>{brl(worth[month])}</dd></div>
        <div className="is-invested"><dt>Você investiu</dt><dd>{brl(invested[month])}</dd></div>
        <div><dt>Rendimento</dt><dd>{gain > 0 ? '+' : ''}{brl(gain)}</dd></div>
      </dl>
      <div className="growth-plot">
        <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" aria-hidden="true">
          <path className="growth-area" d={`${line(worth)}L${W} ${H}L0 ${H}Z`} />
          <path className="growth-invested" d={line(invested)} pathLength={1} />
          <path className="growth-worth" d={line(worth)} pathLength={1} />
        </svg>
        <span className="growth-cursor" style={{ left: `${(month / last) * 100}%` }} aria-hidden="true">
          <i style={{ top: `${(y(worth[month]) / H) * 100}%` }} />
          <i className="is-invested" style={{ top: `${(y(invested[month]) / H) * 100}%` }} />
        </span>
        <input type="range" min={0} max={last} value={month} onChange={(event) => setMonth(Number(event.target.value))} aria-label="Mês da carteira de exemplo" aria-valuetext={`${label}: patrimônio de ${brl(worth[month])}`} />
      </div>
      <p className="growth-caption"><span>{label}</span><span>Carteira fictícia. Arraste no gráfico para ver outros meses.</span></p>
    </div>
  )
}
