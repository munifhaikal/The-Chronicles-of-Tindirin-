<template>
  <DungeonAuthFrame>
    <div>
      <h1 class="card-title">Recover Secret Seal</h1>
      <p class="muted" style="margin: 0">
        6-digit verification seal (valid for 30 minutes while on this screen).
      </p>
    </div>

      <div v-if="errorMsg" class="alert alert-error" role="alert">
        {{ errorMsg }}
      </div>

      <!-- Step 1: Request 6-digit code -->
      <form v-if="!resetSessionId" class="stack" @submit.prevent="requestCode">
        <div class="field">
          <label for="fp-email">Account Email</label>
          <input
            id="fp-email"
            v-model="email"
            class="input"
            type="email"
            name="email"
            autocomplete="username"
            spellcheck="false"
            required
          />
        </div>
        <button type="submit" class="btn btn-primary" :disabled="loading">
          {{ loading ? 'Sending...' : 'Send 6-Digit Verification Code' }}
        </button>
      </form>

      <!-- Step 2: Verify 6-digit code -->
      <form v-else-if="!verified" class="stack" @submit.prevent="verifyCode">
        <div class="alert alert-info" role="status">
          {{ infoMessage }}
        </div>

        <details v-if="demoCode" class="card" style="padding: 0.85rem">
          <summary style="cursor: pointer; font-weight: 600">
            Local demo 6-digit code (SMTP unconfigured or .test domain)
          </summary>
          <p style="margin: 0.5rem 0 0; font-size: 1.25rem; font-weight: 800; letter-spacing: 0.2em">
            {{ demoCode }}
          </p>
        </details>

        <div class="field">
          <label for="fp-code">6-Digit Code</label>
          <input
            id="fp-code"
            v-model="code"
            class="input"
            type="text"
            inputmode="numeric"
            autocomplete="one-time-code"
            maxlength="6"
            pattern="[0-9]{6}"
            placeholder="000000"
            required
          />
        </div>

        <button type="submit" class="btn btn-primary" :disabled="loading">
          {{ loading ? 'Verifying...' : 'Verify Code' }}
        </button>
      </form>

      <!-- Step 3: Set new password -->
      <form v-else class="stack" @submit.prevent="completeReset">
        <div class="alert alert-success" role="status">
          Code verified for {{ email }}. Choose your new password.
        </div>

        <div class="field">
          <label for="fp-new-pw">New Password (min 8 chars)</label>
          <div class="input-wrap">
            <input
              id="fp-new-pw"
              v-model="newPassword"
              class="input input-with-toggle"
              :type="showPw ? 'text' : 'password'"
              autocomplete="new-password"
              minlength="8"
              required
            />
            <button
              type="button"
              class="toggle-pw"
              :aria-pressed="showPw"
              @click="showPw = !showPw"
            >
              {{ showPw ? 'Hide' : 'Show' }}
            </button>
          </div>
        </div>

        <div class="field">
          <label for="fp-confirm-pw">Confirm New Password</label>
          <input
            id="fp-confirm-pw"
            v-model="confirmPassword"
            class="input"
            :type="showPw ? 'text' : 'password'"
            autocomplete="new-password"
            minlength="8"
            required
          />
        </div>

        <button type="submit" class="btn btn-accent" :disabled="loading">
          {{ loading ? 'Updating...' : 'Reset Password' }}
        </button>
      </form>

      <div class="row" style="justify-content: space-between; font-size: 0.92rem">
        <button type="button" class="btn btn-ghost" @click="backToLogin">
          Back to Sign In
        </button>
        <NuxtLink to="/register">Create account</NuxtLink>
      </div>
  </DungeonAuthFrame>
</template>

<script setup lang="ts">
useHead({ title: 'Recover Seal' })

const { apiFetch } = useApi()
const { authFlash } = useAuth()

const email = ref('')
const code = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const showPw = ref(false)
const loading = ref(false)
const errorMsg = ref('')

const resetSessionId = ref('')
const infoMessage = ref('')
const demoCode = ref<string | null>(null)
const verified = ref(false)
const completed = ref(false)

async function cancelActiveReset() {
  if (!resetSessionId.value || completed.value) return
  const sid = resetSessionId.value
  resetSessionId.value = ''
  try {
    await apiFetch('/auth/cancel-reset', {
      method: 'POST',
      body: { reset_session_id: sid },
      token: null,
    })
  } catch {
    // Best-effort cleanup
  }
}

async function requestCode() {
  errorMsg.value = ''
  loading.value = true
  try {
    const res = await apiFetch<{
      message: string
      reset_session_id: string
      demo_code: string | null
    }>('/auth/forgot-password', {
      method: 'POST',
      body: { email: email.value },
      token: null,
    })
    resetSessionId.value = res.reset_session_id
    infoMessage.value = res.message
    demoCode.value = res.demo_code
  } catch (err) {
    errorMsg.value = extractApiError(err, 'Unable to send verification code.')
  } finally {
    loading.value = false
  }
}

async function verifyCode() {
  errorMsg.value = ''
  loading.value = true
  try {
    await apiFetch('/auth/verify-reset-code', {
      method: 'POST',
      body: { reset_session_id: resetSessionId.value, code: code.value },
      token: null,
    })
    verified.value = true
  } catch (err) {
    errorMsg.value = extractApiError(err, 'Verification failed.')
  } finally {
    loading.value = false
  }
}

async function completeReset() {
  errorMsg.value = ''
  loading.value = true
  try {
    const res = await apiFetch<{ message: string }>('/auth/reset-password', {
      method: 'POST',
      body: {
        reset_session_id: resetSessionId.value,
        new_password: newPassword.value,
        confirm_password: confirmPassword.value,
      },
      token: null,
    })
    completed.value = true
    authFlash.value = res.message
    await navigateTo('/login')
  } catch (err) {
    errorMsg.value = extractApiError(err, 'Password reset failed.')
  } finally {
    loading.value = false
  }
}

async function backToLogin() {
  await cancelActiveReset()
  await navigateTo('/login')
}

onBeforeUnmount(() => {
  void cancelActiveReset()
})
</script>
