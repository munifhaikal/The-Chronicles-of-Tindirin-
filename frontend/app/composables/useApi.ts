export function extractApiError(err: unknown, fallback = 'Request failed.'): string {
  const e = err as {
    data?: { detail?: string | Array<{ msg?: string }> }
    statusMessage?: string
    message?: string
  }
  const detail = e?.data?.detail
  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d) => d.msg).filter(Boolean).join(', ') || fallback
  }
  return e?.statusMessage || e?.message || fallback
}

export function resolveApiBase(): string {
  const config = useRuntimeConfig()
  const configured = (config.public.apiBase || '').trim()
  if (configured) {
    return configured
  }
  if (import.meta.client) {
    const port = window.location.port
    if (port === '3000' || port === '3001' || port === '3010') {
      return 'http://127.0.0.1:8401'
    }
    return ''
  }
  return 'http://127.0.0.1:8401'
}

export function useApi() {
  const baseURL = resolveApiBase()

  async function apiFetch<T>(
    path: string,
    options: {
      method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'
      body?: Record<string, unknown>
      token?: string | null
    } = {},
  ): Promise<T> {
    const authStore = useAuthStore()
    const activeToken =
      options.token !== undefined ? options.token : authStore.token
    const headers: Record<string, string> = {}
    if (activeToken) {
      headers.Authorization = `Bearer ${activeToken}`
    }

    return await $fetch<T>(path, {
      baseURL,
      method: options.method || 'GET',
      body: options.body,
      headers,
    })
  }

  return { apiFetch }
}
