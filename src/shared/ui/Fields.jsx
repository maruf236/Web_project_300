import { useId } from 'react'

const base = 'mt-1 block w-full rounded-md border px-3 py-2 text-sm shadow-sm focus:border-brand focus:outline-none'
const ring = (error) => (error ? 'border-red-600' : 'border-slate-300')

function Wrap({ id, label, hint, error, required, children }) {
  return (
    <div className="mb-4">
      <label htmlFor={id} className="block text-sm font-medium text-slate-800">
        {label}{required && <span aria-hidden="true" className="text-red-700"> *</span>}
      </label>
      {children}
      {hint && !error && <p id={`${id}-hint`} className="mt-1 text-xs text-slate-600">{hint}</p>}
      {error && <p id={`${id}-err`} role="alert" className="mt-1 text-xs font-medium text-red-700">{error}</p>}
    </div>
  )
}
const describe = (id, hint, error) => (error ? `${id}-err` : hint ? `${id}-hint` : undefined)

export function TextField({ label, hint, error, required, className = '', ...rest }) {
  const id = useId()
  return (
    <Wrap id={id} label={label} hint={hint} error={error} required={required}>
      <input id={id} required={required} aria-invalid={!!error} aria-describedby={describe(id, hint, error)} className={`${base} ${ring(error)} ${className}`} {...rest} />
    </Wrap>
  )
}

export function SelectField({ label, hint, error, required, options, ...rest }) {
  const id = useId()
  return (
    <Wrap id={id} label={label} hint={hint} error={error} required={required}>
      <select id={id} required={required} aria-invalid={!!error} aria-describedby={describe(id, hint, error)} className={`${base} ${ring(error)}`} {...rest}>
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
    </Wrap>
  )
}

export function TextAreaField({ label, hint, error, required, rows = 4, ...rest }) {
  const id = useId()
  return (
    <Wrap id={id} label={label} hint={hint} error={error} required={required}>
      <textarea id={id} rows={rows} required={required} aria-invalid={!!error} aria-describedby={describe(id, hint, error)} className={`${base} ${ring(error)}`} {...rest} />
    </Wrap>
  )
}

export function Checkbox({ label, error, ...rest }) {
  const id = useId()
  return (
    <div className="mb-4">
      <label htmlFor={id} className="flex items-start gap-2 text-sm text-slate-800">
        <input id={id} type="checkbox" aria-invalid={!!error} className="mt-1 h-4 w-4 rounded border-slate-400" {...rest} />
        <span>{label}</span>
      </label>
      {error && <p role="alert" className="mt-1 text-xs font-medium text-red-700">{error}</p>}
    </div>
  )
}

export function RadioGroup({ legend, name, value, onChange, options }) {
  return (
    <fieldset className="mb-4">
      <legend className="text-sm font-medium text-slate-800">{legend}</legend>
      <div className="mt-2 flex flex-wrap gap-3">
        {options.map((o) => (
          <label key={o.value} className={`flex cursor-pointer items-center gap-2 rounded-md border px-3 py-2 text-sm ${value === o.value ? 'border-brand bg-brand-light' : 'border-slate-300'}`}>
            <input type="radio" name={name} value={o.value} checked={value === o.value} onChange={() => onChange(o.value)} />
            {o.label}
          </label>
        ))}
      </div>
    </fieldset>
  )
}
