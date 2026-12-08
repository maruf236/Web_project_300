// Owner: Sarwar. Small hooks shared by all features.
import { useEffect, useState } from 'react'
import { secondsUntil } from './format.js'

// const { data, error, loading, reload } = useApi(() => get('/api/offers/mine'), [])
export function useApi(fn, deps = []) {
  const [state, setState] = useState({ data: null, error: null, loading: true })
  const [tick, setTick] = useState(0)
  useEffect(() => {
    let alive = true
    setState((s) => ({ ...s, loading: true, error: null }))
    fn().then((data) => alive && setState({ data, error: null, loading: false }))
      .catch((error) => alive && setState({ data: null, error, loading: false }))
    return () => { alive = false }
  }, [...deps, tick]) // eslint-disable-line react-hooks/exhaustive-deps
  return { ...state, reload: () => setTick((t) => t + 1) }
}

// Seconds left until an ISO deadline (for the 10-minute seat hold). Returns null if no deadline.
export function useCountdown(deadlineIso) {
  const [left, setLeft] = useState(deadlineIso ? secondsUntil(deadlineIso) : null)
  useEffect(() => {
    if (!deadlineIso) { setLeft(null); return }
    setLeft(secondsUntil(deadlineIso))
    const t = setInterval(() => setLeft(secondsUntil(deadlineIso)), 1000)
    return () => clearInterval(t)
  }, [deadlineIso])
  return left
}
