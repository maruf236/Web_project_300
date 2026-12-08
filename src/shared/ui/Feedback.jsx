import { createContext, useCallback, useContext, useState } from 'react'

const tone = {
  error: 'border-red-600 bg-red-50 text-red-900',
  success: 'border-green-700 bg-green-50 text-green-900',
  info: 'border-sky-600 bg-sky-50 text-sky-900',
  warning: 'border-amber-600 bg-amber-50 text-amber-900',
}
export function Alert({ variant = 'info', title, children }) {
  return (
    <div role={variant === 'error' ? 'alert' : 'status'} className={`mb-4 rounded-md border-l-4 p-3 text-sm ${tone[variant]}`}>
      {title && <p className="font-semibold">{title}</p>}
      <div>{children}</div>
    </div>
  )
}

export function Spinner({ label = 'Loading' }) {
  return <span role="status" aria-label={label} className="inline-block h-5 w-5 animate-spin rounded-full border-2 border-brand border-t-transparent" />
}
export function FullPageSpinner() {
  return <div className="flex min-h-[40vh] items-center justify-center"><Spinner /></div>
}

// Toasts: const toast = useToast(); toast('Saved', 'success')
const ToastCtx = createContext(() => {})
export const useToast = () => useContext(ToastCtx)
export function ToastProvider({ children }) {
  const [items, setItems] = useState([])
  const push = useCallback((message, variant = 'info') => {
    const id = Math.random().toString(36).slice(2)
    setItems((l) => [...l, { id, message, variant }])
    setTimeout(() => setItems((l) => l.filter((t) => t.id !== id)), 5000)
  }, [])
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div aria-live="polite" className="fixed bottom-4 right-4 z-50 flex w-80 max-w-[90vw] flex-col gap-2">
        {items.map((t) => <div key={t.id} className={`rounded-md border-l-4 p-3 text-sm shadow ${tone[t.variant]}`}>{t.message}</div>)}
      </div>
    </ToastCtx.Provider>
  )
}
