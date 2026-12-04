<script setup lang="ts">
import { storeToRefs } from 'pinia'

useHead({ title: 'Enter Dungeon' })

const { login, authFlash } = useAuth()
const setupStore = useSetupStore()
const { status: setupStatus, loaded: setupLoaded } = storeToRefs(setupStore)

const email = ref('')
const password = ref('')
const showPw = ref(false)
const loading = ref(false)
const errorMsg = ref('')
const flashMsg = ref('')

onMounted(() => {
  if (authFlash.value) {
    flashMsg.value = authFlash.value
    authFlash.value = null
  }
})

async function handleSubmit() {
  errorMsg.value = ''
  loading.value = true
  try {
    await login(email.value, password.value)
    await navigateTo('/')
  } catch (err) {
    errorMsg.value = extractApiError(err, 'Unable to sign in.')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <DungeonAuthFrame>
    <div class="between">
      <div>
        <h1 class="card-title">Enter the Dungeon</h1>
        <p class="muted" style="margin: 0">
          Thy quests, gold, and Hall of Champions rank await.
        </p>
      </div>
      <button
        type="button"
        class="btn btn-ghost"
        style="padding: 0.35rem 0.65rem; font-size: 0.8rem"
        @click="setupStore.openModal()"
      >
        Settings
      </button>
    </div>

    <div
      v-if="setupLoaded && !setupStatus?.email_configured"
      class="alert"
      style="background: rgba(245, 158, 11, 0.14); border: 1px solid var(--brass-dim); color: #fde68a"
      role="status"
    >
      Password reset is off.
      <button
        type="button"
        style="background: none; border: 0; color: #fbbf24; text-decoration: underline; cursor: pointer; padding: 0"
        @click="setupStore.openModal()"
      >
        Add an email in Settings
      </button>
      to enable reset emails.
    </div>

    <div v-if="flashMsg" class="alert alert-success" role="status">
      {{ flashMsg }}
    </div>
    <div v-if="errorMsg" class="alert alert-error" role="alert">
      {{ errorMsg }}
    </div>

    <form class="stack" @submit.prevent="handleSubmit">
      <div class="field">
        <label for="login-email">Email</label>
        <input
          id="login-email"
          v-model="email"
          class="input"
          type="email"
          name="email"
          autocomplete="username"
          spellcheck="false"
          placeholder="player@example.com"
          required
        />
      </div>

      <div class="field">
        <label for="login-password">Password</label>
        <div class="input-wrap">
          <input
            id="login-password"
            v-model="password"
            class="input input-with-toggle"
            :type="showPw ? 'text' : 'password'"
            name="password"
            autocomplete="current-password"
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

      <button type="submit" class="btn btn-primary" :disabled="loading">
        {{ loading ? 'Signing in...' : 'Sign In' }}
      </button>
    </form>

    <div class="between" style="font-size: 0.92rem">
      <NuxtLink to="/forgot-password">Forgot password?</NuxtLink>
      <NuxtLink to="/register">Create an account</NuxtLink>
    </div>
  </DungeonAuthFrame>
</template>
