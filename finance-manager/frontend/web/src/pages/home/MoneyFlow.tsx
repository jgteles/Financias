import { useEffect, useRef, useState } from 'react'
import { palette } from '../../theme'
import { brl, reducedMotion } from './shared'

/** Mês fictício. Entradas e destinos somam o mesmo valor, e cada fio vale R$ 50. */
const STRAND = 50
const sources = [
  { name: 'Salário', value: 5200 },
  { name: 'Trabalho extra', value: 600 },
]
const targets = [
  { name: 'Moradia', value: 1650, color: palette.orange },
  { name: 'Mercado', value: 1000, color: palette.orange },
  { name: 'Transporte', value: 400, color: palette.orange },
  { name: 'Lazer', value: 500, color: palette.orange },
  { name: 'Investimentos', value: 1000, color: palette.yellow },
  { name: 'Sobrou no mês', value: 1250, color: palette.lime },
]

const INTRO = 2000
type Point = { x: number; y: number }
type Strand = { target: number; from: Point; waist: Point; to: Point; seed: number }

const easeOut = (t: number) => 1 - (1 - t) ** 3

export default function MoneyFlow() {
  const rootRef = useRef<HTMLDivElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const activeRef = useRef<number | null>(null)
  const pausedRef = useRef(false)
  const redrawRef = useRef<() => void>(() => undefined)
  const [arrived, setArrived] = useState(reducedMotion)
  const [paused, setPaused] = useState(false)

  useEffect(() => {
    const root = rootRef.current
    const canvas = canvasRef.current
    const context = canvas?.getContext('2d')
    if (!root || !canvas || !context) return

    const still = reducedMotion()
    let strands: Strand[] = []
    let gradients: CanvasGradient[] = []
    let width = 0
    let height = 0
    let frame = 0
    let last = 0
    let clock = still ? INTRO : 0
    let visible = true
    const focus = targets.map(() => 1)

    const layout = () => {
      const box = root.getBoundingClientRect()
      const ratio = Math.min(window.devicePixelRatio || 1, 2)
      width = box.width
      height = box.height
      canvas.width = Math.round(width * ratio)
      canvas.height = Math.round(height * ratio)
      context.setTransform(ratio, 0, 0, ratio, 0, 0)

      const anchor = (element: Element) => {
        const rect = element.getBoundingClientRect()
        return { x: rect.left - box.left, y: rect.top - box.top + rect.height / 2, top: rect.top - box.top, bottom: rect.bottom - box.top }
      }
      const starts = [...root.querySelectorAll('[data-source]')].map(anchor)
      const ends = [...root.querySelectorAll('[data-target]')].map(anchor)
      const narrow = width < 760
      const gap = narrow ? 1.3 : 2.1
      const total = sources.reduce((sum, item) => sum + item.value / STRAND, 0)
      const waistX = width * (narrow ? 0.3 : 0.5)

      const origins = sources.flatMap((source, index) => {
        const count = source.value / STRAND
        // No celular o segundo rótulo fica embaixo dos fios, para o feixe não passar por cima dele.
        const first = narrow && index > 0 ? starts[index].top - 8 - count * gap * 0.65 : starts[index].bottom + 10
        return Array.from({ length: count }, (_, i) => ({ x: -30, y: first + i * gap * 0.65 }))
      })
      const waistY = narrow
        ? (origins[0].y + origins[origins.length - 1].y) / 2
        : (starts[0].bottom + ends[ends.length - 1].y) / 2 - height * 0.03
      strands = []
      targets.forEach((target, index) => {
        const count = target.value / STRAND
        for (let i = 0; i < count; i += 1) {
          const n = strands.length
          strands.push({
            target: index,
            from: origins[n],
            waist: { x: waistX, y: waistY + (n - total / 2) * gap * 0.5 },
            to: { x: ends[index].x - 12, y: ends[index].y + (i - (count - 1) / 2) * gap * 0.62 },
            // Sequência fixa: o desenho é igual em toda visita.
            seed: (n * 0.618034) % 1,
          })
        }
      })
      gradients = targets.map((target, index) => {
        const gradient = context.createLinearGradient(0, 0, ends[index].x, 0)
        gradient.addColorStop(0, palette.lime)
        gradient.addColorStop(0.5, palette.yellow)
        gradient.addColorStop(1, target.color)
        return gradient
      })
    }

    const draw = () => {
      const intro = easeOut(Math.min(clock / INTRO, 1))
      const seconds = clock / 1000
      context.clearRect(0, 0, width, height)
      context.save()
      context.beginPath()
      context.rect(0, 0, width * intro, height)
      context.clip()
      context.lineWidth = width < 760 ? 0.8 : 1.15
      for (const strand of strands) {
        const { from, waist, to, seed } = strand
        const sway = still ? 0 : Math.sin(seconds * 0.55 + seed * 1.4) * Math.min(height * 0.018, 12)
        const path = new Path2D()
        path.moveTo(from.x, from.y)
        path.bezierCurveTo(from.x + (waist.x - from.x) * 0.55, from.y + sway, waist.x - (waist.x - from.x) * 0.32, waist.y + sway, waist.x, waist.y + sway)
        path.bezierCurveTo(waist.x + (to.x - waist.x) * 0.42, waist.y + sway, waist.x + (to.x - waist.x) * 0.45, to.y, to.x, to.y)
        const strength = focus[strand.target]
        context.strokeStyle = gradients[strand.target]
        context.globalAlpha = 0.36 * strength
        context.setLineDash([])
        context.stroke(path)
        if (!still) {
          context.globalAlpha = 0.95 * strength
          context.setLineDash([width * 0.035, width * 0.9])
          context.lineDashOffset = -(seconds * width * (0.1 + seed * 0.05) + seed * width)
          context.stroke(path)
        }
      }
      context.restore()
    }

    const tick = (now: number) => {
      frame = 0
      const delta = last ? Math.min(now - last, 50) : 16
      last = now
      if (!pausedRef.current) clock += delta
      let settling = false
      focus.forEach((value, index) => {
        const goal = activeRef.current === null || activeRef.current === index ? 1 : 0.16
        focus[index] = still ? goal : value + (goal - value) * Math.min(delta / 90, 1)
        if (Math.abs(goal - focus[index]) > 0.01) settling = true
      })
      if (clock > INTRO * 0.55) setArrived(true)
      draw()
      if (visible && (settling || (!pausedRef.current && !still))) request()
    }
    const request = () => {
      if (!frame) frame = requestAnimationFrame(tick)
    }
    const wake = () => { last = 0; request() }
    redrawRef.current = wake

    const resize = new ResizeObserver(() => { layout(); wake() })
    resize.observe(root)
    const observer = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting
      if (visible) wake()
    })
    observer.observe(root)
    // A fonte muda a altura do título e, com ela, a posição dos rótulos.
    document.fonts?.ready.then(() => { if (canvas.isConnected) { layout(); wake() } })

    return () => { cancelAnimationFrame(frame); resize.disconnect(); observer.disconnect() }
  }, [])

  const highlight = (index: number | null) => { activeRef.current = index; redrawRef.current() }
  const togglePause = () => { pausedRef.current = !paused; setPaused(!paused); redrawRef.current() }

  return (
    <div ref={rootRef} className={`flow${arrived ? ' is-arrived' : ''}`}>
      <canvas ref={canvasRef} aria-hidden="true" />
      <ul className="flow-sources" aria-label="O que entrou no mês de exemplo">
        {sources.map((item) => <li key={item.name} data-source><span>{item.name}</span><strong>{brl(item.value)}</strong></li>)}
      </ul>
      <ul className="flow-targets" aria-label="Para onde foi o dinheiro no mês de exemplo" onPointerLeave={() => highlight(null)}>
        {targets.map((item, index) => (
          <li key={item.name} data-target onPointerEnter={() => highlight(index)}><span>{item.name}</span><strong>{brl(item.value)}</strong></li>
        ))}
      </ul>
      <p className="flow-note">
        <span>Mês fictício. Cada fio vale {brl(STRAND)}.</span>
        <button type="button" className="flow-pause" onClick={togglePause}>{paused ? 'Retomar animação' : 'Pausar animação'}</button>
      </p>
    </div>
  )
}
