import { defineStore } from 'pinia'

export interface SetupStatus {
  configured: boolean
  openai_key_configured: boolean
  openai_key_masked: string
  openai_model: string
  email_configured: boolean
  email_address: string
  smtp_host: string
  smtp_port: number
  db_backend: string
}

export const useSetupStore = defineStore('setup', () => {
  const { apiFetch } = useApi()

  const status = ref<SetupStatus | null>(null)
  const loaded = ref(false)
  const modalOpen = ref(false)
  const busy = ref(false)

  async function fetchStatus(autoPromptFirstRun = true): Promise<SetupStatus | null> {
    try {
      const res = await apiFetch<SetupStatus>('/setup/status', { token: null })
      status.value = res
      loaded.value = true
      if (autoPromptFirstRun && !res.configured) {
        modalOpen.value = true
      }
      return res
    } catch {
      loaded.value = true
      return null
    }
  }

  async function testOpenAI(apiKey: string, model = 'gpt-4o-mini'): Promise<{ ok: boolean; model: string }> {
    return await apiFetch<{ ok: boolean; model: string }>('/setup/test-openai', {
      method: 'POST',
      body: { api_key: apiKey, model },
      token: null,
    })
  }

  async function testEmail(payload: {
    email_address: string
    app_password: string
    smtp_host?: string
    smtp_port?: number | null
  }): Promise<{ ok: boolean; message: string }> {
    return await apiFetch<{ ok: boolean; message: string }>('/setup/test-email', {
      method: 'POST',
      body: payload,
      token: null,
    })
  }

  async function saveSetup(payload: {
    openai_api_key?: string | null
    openai_model?: string | null
    email_address?: string | null
    email_app_password?: string | null
    smtp_host?: string | null
    smtp_port?: number | null
    skip_email?: boolean
  }): Promise<SetupStatus> {
    busy.value = true
    try {
      const res = await apiFetch<SetupStatus>('/setup/save', {
        method: 'POST',
        body: payload,
        token: null,
      })
      status.value = res
      loaded.value = true
      modalOpen.value = false
      return res
    } finally {
      busy.value = false
    }
  }

  function openModal() {
    modalOpen.value = true
  }

  function closeModal() {
    if (status.value?.configured) {
      modalOpen.value = false
    }
  }

  return {
    status,
    loaded,
    modalOpen,
    busy,
    fetchStatus,
    testOpenAI,
    testEmail,
    saveSetup,
    openModal,
    closeModal,
  }
})
