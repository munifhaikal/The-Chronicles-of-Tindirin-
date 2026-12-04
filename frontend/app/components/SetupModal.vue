<script setup lang="ts">
import { storeToRefs } from 'pinia'

const setupStore = useSetupStore()
const { status, modalOpen, busy } = storeToRefs(setupStore)

const openModel = computed({
  get: () => modalOpen.value,
  set: (val: boolean) => {
    if (!val && !canDismiss.value) return
    modalOpen.value = val
  },
})

const canDismiss = computed(() => Boolean(status.value?.configured))

const apiKey = ref('')
const showApiKey = ref(false)
const keyTested = ref(false)
const keyTesting = ref(false)
const keyTestOk = ref(false)
const keyTestMsg = ref('')

const showAdvanced = ref(false)
const model = ref('gpt-4o-mini')

const emailAddress = ref('')
const appPassword = ref('')
const showAppPassword = ref(false)
const customProvider = ref(false)
const smtpHost = ref('')
const smtpPort = ref('587')
const emailTesting = ref(false)
const emailTestOk = ref(false)
const emailTestMsg = ref('')

const saveError = ref('')
const liveStatusMsg = ref('')

const detectedPreset = computed(() => {
  const addr = emailAddress.value.trim().toLowerCase()
  const domain = addr.includes('@') ? addr.split('@')[1] || '' : ''
  if (domain === 'gmail.com' || domain === 'googlemail.com') {
    return { name: 'Gmail', host: 'smtp.gmail.com', port: '465' }
  }
  if (['outlook.com', 'hotmail.com', 'live.com', 'msn.com'].includes(domain)) {
    return { name: 'Outlook', host: 'smtp.office365.com', port: '587' }
  }
  if (['yahoo.com', 'ymail.com', 'rocketmail.com'].includes(domain)) {
    return { name: 'Yahoo', host: 'smtp.mail.yahoo.com', port: '465' }
  }
  return null
})

watch(
  modalOpen,
  (isOpen) => {
    if (!isOpen) return
    const st = status.value
    apiKey.value = ''
    showApiKey.value = false
    keyTested.value = Boolean(st?.openai_key_configured)
    keyTestOk.value = Boolean(st?.openai_key_configured)
    keyTestMsg.value = st?.openai_key_configured
      ? `Saved key active (${st.openai_key_masked}). Enter a new key above only if replacing it.`
      : ''
    model.value = st?.openai_model || 'gpt-4o-mini'
    emailAddress.value = st?.email_address || ''
    appPassword.value = ''
    smtpHost.value = st?.smtp_host || ''
    smtpPort.value = String(st?.smtp_port || 587)
    emailTestOk.value = false
    emailTestMsg.value = ''
    saveError.value = ''
  },
  { immediate: true },
)

watch(apiKey, (val) => {
  if (val.trim()) {
    keyTested.value = false
    keyTestOk.value = false
    keyTestMsg.value = ''
  } else if (status.value?.openai_key_configured) {
    keyTested.value = true
    keyTestOk.value = true
    keyTestMsg.value = `Using saved key (${status.value.openai_key_masked}).`
  } else {
    keyTested.value = false
    keyTestOk.value = false
    keyTestMsg.value = ''
  }
})

watch(emailAddress, () => {
  emailTestOk.value = false
  emailTestMsg.value = ''
  if (!customProvider.value && detectedPreset.value) {
    smtpHost.value = detectedPreset.value.host
    smtpPort.value = detectedPreset.value.port
  }
})

const canSave = computed(() => {
  if (apiKey.value.trim()) {
    return keyTested.value && keyTestOk.value
  }
  return Boolean(status.value?.openai_key_configured)
})

async function handleTestKey() {
  saveError.value = ''
  keyTestMsg.value = ''
  keyTestOk.value = false
  if (!apiKey.value.trim()) {
    keyTestMsg.value = 'Paste your OpenAI API key first.'
    return
  }
  keyTesting.value = true
  try {
    const res = await setupStore.testOpenAI(apiKey.value.trim(), model.value.trim() || 'gpt-4o-mini')
    keyTested.value = true
    keyTestOk.value = res.ok
    keyTestMsg.value = `Key verified with ${res.model}.`
    liveStatusMsg.value = keyTestMsg.value
  } catch (err) {
    keyTested.value = false
    keyTestOk.value = false
    keyTestMsg.value = extractApiError(err, 'OpenAI rejected this API key.')
    liveStatusMsg.value = keyTestMsg.value
  } finally {
    keyTesting.value = false
  }
}

async function handleTestEmail() {
  saveError.value = ''
  emailTestMsg.value = ''
  emailTestOk.value = false
  if (!emailAddress.value.trim() || !appPassword.value.trim()) {
    emailTestMsg.value = 'Enter both an email address and its app password.'
    return
  }
  emailTesting.value = true
  try {
    const parsedPort = Number(smtpPort.value)
    const res = await setupStore.testEmail({
      email_address: emailAddress.value.trim(),
      app_password: appPassword.value,
      smtp_host: customProvider.value ? smtpHost.value.trim() : detectedPreset.value?.host || '',
      smtp_port: Number.isFinite(parsedPort) && parsedPort > 0 ? parsedPort : null,
    })
    emailTestOk.value = res.ok
    emailTestMsg.value = res.message
    liveStatusMsg.value = res.message
  } catch (err) {
    emailTestOk.value = false
    emailTestMsg.value = extractApiError(err, 'Unable to send test email.')
    liveStatusMsg.value = emailTestMsg.value
  } finally {
    emailTesting.value = false
  }
}

async function handleSave(skipEmail: boolean) {
  saveError.value = ''
  if (!canSave.value) {
    saveError.value = 'Test your OpenAI API key before saving.'
    return
  }
  const parsedPort = Number(smtpPort.value)
  try {
    await setupStore.saveSetup({
      openai_api_key: apiKey.value.trim() || null,
      openai_model: model.value.trim() || 'gpt-4o-mini',
      email_address: skipEmail ? null : emailAddress.value.trim() || null,
      email_app_password: skipEmail ? null : appPassword.value.trim() || null,
      smtp_host: skipEmail
        ? null
        : (customProvider.value ? smtpHost.value.trim() : detectedPreset.value?.host || '') || null,
      smtp_port:
        skipEmail || !Number.isFinite(parsedPort) || parsedPort <= 0 ? null : parsedPort,
      skip_email: skipEmail,
    })
  } catch (err) {
    saveError.value = extractApiError(err, 'Unable to save setup.')
  }
}
</script>

<template>
  <UModal
    v-model:open="openModel"
    :dismissible="canDismiss"
    :close="canDismiss"
    title="Game Setup & Realm Keys"
    description="Your OpenAI key is saved locally in your user data folder and never exposed back to the browser."
  >
    <template #body>
      <div class="stack" style="gap: 1rem">
        <div class="visually-hidden" aria-live="polite">{{ liveStatusMsg }}</div>

        <UAlert
          v-if="saveError"
          color="error"
          variant="soft"
          :title="saveError"
        />

        <!-- 1. Required OpenAI API Key -->
        <section class="stack" style="gap: 0.55rem">
          <div class="between">
            <label for="setup-openai-key" style="font-weight: 700; font-size: 0.92rem">
              OpenAI API Key <span style="color: #fbbf24">*</span>
            </label>
            <a
              href="https://platform.openai.com/api-keys"
              target="_blank"
              rel="noopener noreferrer"
              style="font-size: 0.8rem"
            >
              Where do I get a key?
            </a>
          </div>

          <div v-if="status?.openai_key_configured" class="row">
            <UBadge color="success" variant="soft">
              Saved: {{ status.openai_key_masked }}
            </UBadge>
            <span class="muted" style="font-size: 0.78rem">Backend DB: {{ status.db_backend }}</span>
          </div>

          <div class="row" style="align-items: stretch">
            <div style="flex: 1; min-width: 200px">
              <input
                id="setup-openai-key"
                v-model="apiKey"
                class="input"
                :type="showApiKey ? 'text' : 'password'"
                name="openai_api_key"
                autocomplete="off"
                autocapitalize="none"
                spellcheck="false"
                :placeholder="status?.openai_key_configured ? 'Enter new key to replace saved key' : 'sk-...'"
              />
            </div>
            <UButton
              type="button"
              variant="outline"
              color="neutral"
              :aria-pressed="showApiKey"
              @click="showApiKey = !showApiKey"
            >
              {{ showApiKey ? 'Hide' : 'Show' }}
            </UButton>
            <UButton
              type="button"
              color="warning"
              :loading="keyTesting"
              @click="handleTestKey"
            >
              Test key
            </UButton>
          </div>

          <p
            v-if="keyTestMsg"
            :style="{
              margin: 0,
              fontSize: '0.82rem',
              color: keyTestOk ? '#6ee7b7' : '#fca5a5',
            }"
          >
            {{ keyTestMsg }}
          </p>

          <!-- Optional Model under Advanced -->
          <UCollapsible v-model:open="showAdvanced">
            <UButton
              type="button"
              variant="link"
              color="neutral"
              size="xs"
              style="padding-left: 0"
            >
              {{ showAdvanced ? '▾ Hide Advanced' : '▸ Advanced (Model)' }}
            </UButton>
            <template #content>
              <div class="field" style="padding-top: 0.5rem">
                <label for="setup-model">OpenAI Model</label>
                <input
                  id="setup-model"
                  v-model="model"
                  class="input"
                  type="text"
                  name="openai_model"
                  autocomplete="off"
                  spellcheck="false"
                  placeholder="gpt-4o-mini"
                />
              </div>
            </template>
          </UCollapsible>
        </section>

        <hr style="border: 0; border-top: 1px solid var(--brass-dim); margin: 0" />

        <!-- 2. Optional Email for Password Reset -->
        <section class="stack" style="gap: 0.55rem">
          <div class="between">
            <span style="font-weight: 700; font-size: 0.92rem">
              Password Reset Email <span class="muted">(Optional)</span>
            </span>
            <UBadge v-if="detectedPreset" color="info" variant="soft">
              Preset: {{ detectedPreset.name }}
            </UBadge>
          </div>

          <p class="muted" style="margin: 0; font-size: 0.8rem">
            Needed only if you want Forgot Password emails to send. A forgotten password cannot be
            recovered without email. Use an <strong>app password</strong> (not your normal login
            password; in Gmail: Google Account → Security → 2-Step Verification → App passwords).
          </p>

          <div class="field">
            <label for="setup-email">Email Address</label>
            <input
              id="setup-email"
              v-model="emailAddress"
              class="input"
              type="email"
              name="email_address"
              autocomplete="email"
              spellcheck="false"
              placeholder="you@gmail.com"
            />
          </div>

          <div class="field">
            <label for="setup-app-password">Email App Password</label>
            <div class="row">
              <div style="flex: 1">
                <input
                  id="setup-app-password"
                  v-model="appPassword"
                  class="input"
                  :type="showAppPassword ? 'text' : 'password'"
                  name="email_app_password"
                  autocomplete="off"
                  spellcheck="false"
                  placeholder="16-character app password"
                />
              </div>
              <UButton
                type="button"
                variant="outline"
                color="neutral"
                :aria-pressed="showAppPassword"
                @click="showAppPassword = !showAppPassword"
              >
                {{ showAppPassword ? 'Hide' : 'Show' }}
              </UButton>
            </div>
          </div>

          <div class="between">
            <UButton
              type="button"
              variant="link"
              color="neutral"
              size="xs"
              style="padding-left: 0"
              @click="customProvider = !customProvider"
            >
              {{ customProvider ? 'Use auto-detected SMTP preset' : 'Other provider (custom SMTP host & port)' }}
            </UButton>
            <UButton
              type="button"
              variant="outline"
              color="info"
              size="sm"
              :loading="emailTesting"
              @click="handleTestEmail"
            >
              Test email
            </UButton>
          </div>

          <div v-if="customProvider" class="row">
            <div class="field" style="flex: 2">
              <label for="setup-smtp-host">SMTP Host</label>
              <input
                id="setup-smtp-host"
                v-model="smtpHost"
                class="input"
                type="text"
                placeholder="smtp.example.com"
              />
            </div>
            <div class="field" style="flex: 1">
              <label for="setup-smtp-port">Port</label>
              <input
                id="setup-smtp-port"
                v-model="smtpPort"
                class="input"
                type="text"
                inputmode="numeric"
                placeholder="587"
              />
            </div>
          </div>

          <p
            v-if="emailTestMsg"
            :style="{
              margin: 0,
              fontSize: '0.82rem',
              color: emailTestOk ? '#6ee7b7' : '#fca5a5',
            }"
          >
            {{ emailTestMsg }}
          </p>
        </section>
      </div>
    </template>

    <template #footer>
      <div class="between" style="width: 100%; gap: 0.65rem">
        <UButton
          v-if="canDismiss"
          type="button"
          variant="ghost"
          color="neutral"
          @click="setupStore.closeModal()"
        >
          Close
        </UButton>
        <div v-else />

        <div class="row">
          <UButton
            type="button"
            variant="outline"
            color="neutral"
            :disabled="!canSave || busy"
            @click="handleSave(true)"
          >
            Skip email
          </UButton>
          <UButton
            type="button"
            color="primary"
            :disabled="!canSave || busy"
            :loading="busy"
            @click="handleSave(false)"
          >
            Save and play
          </UButton>
        </div>
      </div>
    </template>
  </UModal>
</template>
