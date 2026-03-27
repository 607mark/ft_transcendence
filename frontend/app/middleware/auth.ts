import { useUserStore } from '@/stores/user';
export default defineNuxtRouteMiddleware((to, from) => {
  const user = useUserStore()

  if (!user.isLoggedIn) {
    return abortNavigation(createError({
      statusCode: 404,
      statusMessage: 'Page not found'
    }))
  }
})