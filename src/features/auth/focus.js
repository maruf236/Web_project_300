// Owner: Tamim (T13 accessibility): after a failed validation, move the keyboard focus to the first wrong field.
export function focusFirstInvalid(form) {
  if (!form) return
  setTimeout(() => form.querySelector('[aria-invalid="true"]')?.focus(), 0)   // wait until the error messages are drawn
}
