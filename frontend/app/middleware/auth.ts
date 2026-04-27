import { useUserStore } from '@/stores/user';
export default defineNuxtRouteMiddleware(async (to, from) => {
  const user = useUserStore()

  // Auth state is persisted in localStorage, so server-side route checks cannot
  // reliably determine login status on full page refresh.
  if (import.meta.server) {
    return
  }

  if (!user.isLoggedIn) {
    await user.setTokenRetrieveProfile()
  }
  
  if (!user.isLoggedIn) {
    return await navigateTo('/', { replace: true })
    /*
    return abortNavigation(createError({
      statusCode: 404,
      statusMessage: 'Page not found'
    }))
    */
  }
})