import { useUserStore } from '@/stores/user';
export default defineNuxtRouteMiddleware((to, from) => {
  const user = useUserStore()

  if (!user.user) {
    return navigateTo("/login")
  }
})