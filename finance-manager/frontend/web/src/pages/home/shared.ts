import { useEffect, useRef, useState } from 'react'

export const brl = (value: number, digits = 0) =>
  value.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', minimumFractionDigits: digits, maximumFractionDigits: digits })

export const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

/** Número que caminha até o novo valor em vez de trocar de uma vez. */
export function useRollingNumber(target: number, duration = 600) {
  const [value, setValue] = useState(target)
  const current = useRef(target)
  useEffect(() => {
    const from = current.current
    if (from === target) return
    let frame = 0
    let start = 0
    const step = (now: number) => {
      start ||= now
      const t = reducedMotion() ? 1 : Math.min((now - start) / duration, 1)
      current.current = from + (target - from) * (1 - (1 - t) ** 3)
      setValue(current.current)
      if (t < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
    return () => cancelAnimationFrame(frame)
  }, [target, duration])
  return value
}

/** Fica verdadeiro na primeira vez em que o elemento aparece na tela. */
export function useSeen<T extends Element>(threshold = 0.35) {
  const ref = useRef<T>(null)
  const [seen, setSeen] = useState(false)
  useEffect(() => {
    if (!ref.current) return
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) { setSeen(true); observer.disconnect() }
    }, { threshold })
    observer.observe(ref.current)
    return () => observer.disconnect()
  }, [threshold])
  return { ref, seen }
}
