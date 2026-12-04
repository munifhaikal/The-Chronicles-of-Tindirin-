<template>
  <main class="page-shell stack">
    <section v-if="user" class="card stack">
      <div class="between">
        <div>
          <h1 class="card-title">Hero Sheet</h1>
          <p class="muted" style="margin: 0">
            Manage thy display name, secret password, and personal quest record.
          </p>
        </div>
        <div class="row">
          <span :class="rankMeta.badgeClass">{{ rankMeta.title }}</span>
          <span class="pill pill-accent">In-Game ID: @{{ user.in_game_id }}</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-box">
          <div class="muted" style="font-size: 0.82rem">Rank Title</div>
          <div class="stat-value" style="color: #fbbf24">{{ rankMeta.title }}</div>
        </div>
        <div class="stat-box">
          <div class="muted" style="font-size: 0.82rem">Global Rank</div>
          <div class="stat-value">{{ stats?.rank ? `#${stats.rank}` : '—' }}</div>
        </div>
        <div class="stat-box">
          <div class="muted" style="font-size: 0.82rem">Total Gold</div>
          <div class="stat-value" style="color: #6ee7b7">{{ stats?.total_score ?? 0 }}</div>
        </div>
        <div class="stat-box">
          <div class="muted" style="font-size: 0.82rem">Wins / Quests</div>
          <div class="stat-value">
            {{ stats?.wins ?? 0 }} / {{ stats?.games_played ?? 0 }}
          </div>
        </div>
        <div class="stat-box">
          <div class="muted" style="font-size: 0.82rem">Win Rate</div>
          <div class="stat-value">{{ stats?.win_rate ?? 0 }}%</div>
        </div>
        <div class="stat-box">
          <div class="muted" style="font-size: 0.82rem">Best Turns</div>
          <div class="stat-value">{{ stats?.best_turns ?? '—' }}</div>
        </div>
      </div>
    </section>

    <div class="arena-grid" style="grid-template-columns: repeat(auto-fit, minmax(300px, 1fr))">
      <!-- Update Username -->
      <section class="card stack">
        <h2 class="card-title" style="font-size: 1.15rem">Display Username</h2>
        <div v-if="nameSuccess" class="alert alert-success" role="status">
          {{ nameSuccess }}
        </div>
        <div v-if="nameError" class="alert alert-error" role="alert">
          {{ nameError }}
        </div>

        <form class="stack" @submit.prevent="handleUsername">
          <div class="field">
            <label for="profile-username">Username (2–40 chars)</label>
            <input
              id="profile-username"
              v-model="newUsername"
              class="input"
              type="text"
              minlength="2"
              maxlength="40"
              required
            />
          </div>
          <div class="field">
            <label for="profile-id">Permanent In-Game ID</label>
            <input
              id="profile-id"
              class="input"
              type="text"
              :value="user?.in_game_id || ''"
              disabled
            />
          </div>
          <button type="submit" class="btn btn-primary" :disabled="nameLoading">
            {{ nameLoading ? 'Saving...' : 'Save Username' }}
          </button>
        </form>
      </section>

      <!-- Change Password -->
      <section class="card stack">
        <h2 class="card-title" style="font-size: 1.15rem">Change Password</h2>
        <div v-if="pwSuccess" class="alert alert-success" role="status">
          {{ pwSuccess }}
        </div>
        <div v-if="pwError" class="alert alert-error" role="alert">
          {{ pwError }}
        </div>

        <form class="stack" @submit.prevent="handlePassword">
          <div class="field">
            <label for="cur-pw">Current Password</label>
            <input
              id="cur-pw"
              v-model="currentPassword"
              class="input"
              :type="showPw ? 'text' : 'password'"
              autocomplete="current-password"
              required
            />
          </div>
          <div class="field">
            <label for="new-pw">New Password (min 8 chars)</label>
            <div class="input-wrap">
              <input
                id="new-pw"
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
            <label for="conf-pw">Confirm New Password</label>
            <input
              id="conf-pw"
              v-model="confirmPassword"
              class="input"
              :type="showPw ? 'text' : 'password'"
              autocomplete="new-password"
              minlength="8"
              required
            />
          </div>
          <button type="submit" class="btn btn-primary" :disabled="pwLoading">
            {{ pwLoading ? 'Updating...' : 'Change Password' }}
          </button>
        </form>
      </section>
    </div>
  </main>
</template>

<script setup lang="ts">
import { getRankTitle } from '~/utils/ranks'

useHead({ title: 'Hero Sheet' })

const { user, stats, fetchMe, updateUsername, changePassword } = useAuth()
const rankMeta = computed(() =>
  getRankTitle(stats.value?.rank, stats.value?.total_score),
)

const newUsername = ref('')
const nameLoading = ref(false)
const nameError = ref('')
const nameSuccess = ref('')

const currentPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const showPw = ref(false)
const pwLoading = ref(false)
const pwError = ref('')
const pwSuccess = ref('')

onMounted(async () => {
  await fetchMe()
  if (user.value) {
    newUsername.value = user.value.username
  }
})

async function handleUsername() {
  nameError.value = ''
  nameSuccess.value = ''
  nameLoading.value = true
  try {
    const updated = await updateUsername(newUsername.value)
    newUsername.value = updated.username
    nameSuccess.value = `Username updated to "${updated.username}".`
  } catch (err) {
    nameError.value = extractApiError(err, 'Unable to update username.')
  } finally {
    nameLoading.value = false
  }
}

async function handlePassword() {
  pwError.value = ''
  pwSuccess.value = ''
  pwLoading.value = true
  try {
    const msg = await changePassword({
      current_password: currentPassword.value,
      new_password: newPassword.value,
      confirm_password: confirmPassword.value,
    })
    currentPassword.value = ''
    newPassword.value = ''
    confirmPassword.value = ''
    pwSuccess.value = msg
  } catch (err) {
    pwError.value = extractApiError(err, 'Unable to change password.')
  } finally {
    pwLoading.value = false
  }
}
</script>
