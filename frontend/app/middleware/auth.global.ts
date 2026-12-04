const PUBLIC_ROUTES = new Set(['/login', '/register', '/forgot-password'])

export default defineNuxtRouteMiddleware(async (to) => {
  if (import.meta.server) {
    return
  }

  const setupStore = useSetupStore()
  if (!setupStore.loaded) {
    await setupStore.fetchStatus(true)
  }

  const authStore = useAuthStore()
  await authStore.initAuth()

  const isPublic = PUBLIC_ROUTES.has(to.path)
  if (!authStore.user && !isPublic) {
    return navigateTo('/login')
  }
  if (authStore.user && (to.path === '/login' || to.path === '/register')) {
    return navigateTo('/')
  }
})
