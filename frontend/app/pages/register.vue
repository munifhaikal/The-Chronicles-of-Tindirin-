<template>
  <DungeonAuthFrame>
    <div>
      <h1 class="card-title">Forge Thy Hero</h1>
      <p class="muted" style="margin: 0">
        Claim a permanent, unique In-Game ID for the Hall of Champions.
      </p>
    </div>

      <div v-if="errorMsg" class="alert alert-error" role="alert">
        {{ errorMsg }}
      </div>

      <form class="stack" @submit.prevent="handleSubmit">
        <div class="field">
          <label for="reg-id">In-Game ID (unique, 3–24 chars)</label>
          <input
            id="reg-id"
            v-model="inGameId"
            class="input"
            type="text"
            name="in_game_id"
            autocomplete="off"
            spellcheck="false"
            autocapitalize="off"
            pattern="[A-Za-z0-9_-]{3,24}"
            placeholder="e.g. AceGuesser_99"
            required
          />
        </div>

        <div class="field">
          <label for="reg-username">Display Username</label>
          <input
            id="reg-username"
            v-model="username"
            class="input"
            type="text"
            name="username"
            autocomplete="nickname"
            minlength="2"
            maxlength="40"
            placeholder="Your display name"
            required
          />
        </div>

        <div class="field">
          <label for="reg-email">Email</label>
          <input
            id="reg-email"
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
          <label for="reg-pw">Password (min 8 chars)</label>
          <div class="input-wrap">
            <input
              id="reg-pw"
              v-model="password"
              class="input input-with-toggle"
              :type="showPw ? 'text' : 'password'"
              name="password"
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
          <label for="reg-pw2">Confirm Password</label>
          <input
            id="reg-pw2"
            v-model="confirmPassword"
            class="input"
            :type="showPw ? 'text' : 'password'"
            name="confirm_password"
            autocomplete="new-password"
            minlength="8"
            required
          />
        </div>

        <button type="submit" class="btn btn-primary" :disabled="loading">
          {{ loading ? 'Creating account...' : 'Create Account' }}
        </button>
      </form>

      <div class="row" style="justify-content: center; font-size: 0.92rem">
        <span class="muted">Already registered?</span>
        <NuxtLink to="/login">Sign in</NuxtLink>
      </div>
  </DungeonAuthFrame>
</template>

<script setup lang="ts">
useHead({ title: 'Forge Hero' })

const { register, authFlash } = useAuth()

const inGameId = ref('')
const username = ref('')
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const showPw = ref(false)
const loading = ref(false)
const errorMsg = ref('')

async function handleSubmit() {
  errorMsg.value = ''
  loading.value = true
  try {
    const created = await register({
      in_game_id: inGameId.value,
      username: username.value,
      email: email.value,
      password: password.value,
      confirm_password: confirmPassword.value,
    })
    authFlash.value = `Account created for @${created.in_game_id}. You can sign in now.`
    await navigateTo('/login')
  } catch (err) {
    errorMsg.value = extractApiError(err, 'Unable to create account.')
  } finally {
    loading.value = false
  }
}
</script>
