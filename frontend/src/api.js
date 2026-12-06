const API_URL = import.meta.env.VITE_API_URL

if (!API_URL) {
  throw new Error('VITE_API_URL is missing from the root .env')
}

export async function apiRequest(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...options.headers },
  })

  const data = await res.json().catch(() => ({}))

  if (!res.ok) {
    const fieldErrors = {}
    const statusMessage = res.statusText
      ? `HTTP ${res.status} ${res.statusText}`
      : `HTTP ${res.status}`
    let message = `Request failed (${statusMessage})`

    if (data.field) {
      fieldErrors[data.field] = data.detail
      message = data.detail
    } else if (Array.isArray(data.detail)) {
      for (const err of data.detail) {
        const field = err.loc?.[err.loc.length - 1]
        if (field) fieldErrors[field] = err.msg
      }
      message = 'Please review invalid fields and try again.'
    } else if (typeof data.detail === 'string') {
      message = data.detail
    }

    throw { message, fieldErrors }
  }

  return data
}
