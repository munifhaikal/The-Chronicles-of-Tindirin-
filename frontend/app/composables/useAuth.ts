import { storeToRefs } from 'pinia'

export function useAuth() {
  const store = useAuthStore()
  const { token, user, stats, initialized, authFlash } = storeToRefs(store)

  return {
    token,
    user,
    stats,
    initialized,
    authFlash,
    initAuth: store.initAuth,
    fetchMe: store.fetchMe,
    login: store.login,
    register: store.register,
    logout: store.logout,
    updateUsername: store.updateUsername,
    changePassword: store.changePassword,
  }
}
