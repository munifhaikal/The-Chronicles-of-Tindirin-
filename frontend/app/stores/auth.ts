import { useLocalStorage } from '@vueuse/core'
import { defineStore } from 'pinia'

export interface LoadoutBonuses {
  extra_turns: number
  hint_reduction: number
  gold_bonus_pct: number
}

export interface UserProfile {
  user_id: string
  in_game_id: string
  username: string
  email: string
  gold: number
  equipped_armor: string
  equipped_sword: string
  equipped_pet: string
  bonuses: LoadoutBonuses
  created_at: string
}

export interface UserStats {
  games_played: number
  wins: number
  losses: number
  active_games: number
  win_rate: number
  best_turns: number | null
  total_score: number
  rank: number | null
}

export const useAuthStore = defineStore('auth', () => {
  const { apiFetch } = useApi()

  const storedToken = useLocalStorage<string>('twenty_questions_token', '')
  const token = computed(() => storedToken.value || null)
  const user = ref<UserProfile | null>(null)
  const stats = ref<UserStats | null>(null)
  const initialized = ref(false)
  const authFlash = ref<string | null>(null)

  function setSession(nextToken: string | null, nextUser: UserProfile | null) {
    storedToken.value = nextToken ?? ''
    user.value = nextUser
    if (!nextUser) {
      stats.value = null
    }
  }

  function syncUser(nextUser: UserProfile) {
    user.value = nextUser
  }

  function setGold(nextGold: number) {
    if (user.value) {
      user.value = { ...user.value, gold: nextGold }
    }
  }

  async function fetchMe(): Promise<boolean> {
    if (!token.value) {
      return false
    }
    try {
      const res = await apiFetch<{ user: UserProfile; stats: UserStats }>('/me')
      user.value = res.user
      stats.value = res.stats
      return true
    } catch {
      setSession(null, null)
      return false
    }
  }

  async function initAuth(): Promise<void> {
    if (initialized.value) {
      return
    }
    if (import.meta.client) {
      if (token.value) {
        await fetchMe()
      }
      initialized.value = true
    }
  }

  async function login(email: string, password: string): Promise<void> {
    const res = await apiFetch<{ token: string; user: UserProfile }>('/auth/login', {
      method: 'POST',
      body: { email, password },
      token: null,
    })
    setSession(res.token, res.user)
    initialized.value = true
    await fetchMe()
  }

  async function register(payload: {
    in_game_id: string
    username: string
    email: string
    password: string
    confirm_password: string
  }): Promise<UserProfile> {
    const res = await apiFetch<{ user: UserProfile }>('/auth/register', {
      method: 'POST',
      body: payload,
      token: null,
    })
    return res.user
  }

  async function logout(): Promise<void> {
    try {
      if (token.value) {
        await apiFetch('/auth/logout', { method: 'POST' })
      }
    } catch {
      // Ignore network/expired errors during sign-out
    } finally {
      setSession(null, null)
      const gameStore = useGameStore()
      gameStore.resetLocal()
      const shopStore = useShopStore()
      shopStore.resetLocal()
      await navigateTo('/login')
    }
  }

  async function updateUsername(username: string): Promise<UserProfile> {
    const res = await apiFetch<{ user: UserProfile }>('/me/username', {
      method: 'PATCH',
      body: { username },
    })
    user.value = res.user
    return res.user
  }

  async function changePassword(payload: {
    current_password: string
    new_password: string
    confirm_password: string
  }): Promise<string> {
    const res = await apiFetch<{ message: string }>('/me/change-password', {
      method: 'POST',
      body: payload,
    })
    return res.message
  }

  return {
    token,
    user,
    stats,
    initialized,
    authFlash,
    setSession,
    syncUser,
    setGold,
    initAuth,
    fetchMe,
    login,
    register,
    logout,
    updateUsername,
    changePassword,
  }
})
