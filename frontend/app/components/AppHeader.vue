<script setup lang="ts">
import { useUserStore } from '@/stores/user';

//mounted()
//{
  const store = useUserStore();
  const isLoggedIn = computed(() => store.user.id != -1); 
  const headerUsername = computed(() => {
    const displayName = store.user.profile.display_name?.trim()
    return displayName || store.user.username || 'Profile'
  })
  const headerAvatarSrc = computed(() => store.user.profile.avatarUrl || DEFAULT_AVATAR)
  const profileLink = computed(() => {
    return store.user.id > 0 ? `/users/${store.user.id}` : '/profile'
  })
  let presenceHeartbeatId: number | null = null

  const stopPresenceHeartbeat = () => {
    if (presenceHeartbeatId !== null) {
      window.clearInterval(presenceHeartbeatId)
      presenceHeartbeatId = null
    }
  }

  const startPresenceHeartbeat = () => {
    stopPresenceHeartbeat()

    if (!isLoggedIn.value || !store.token) {
      return
    }

    void store.pingPresence()
    presenceHeartbeatId = window.setInterval(() => {
      if (!isLoggedIn.value || !store.token) {
        stopPresenceHeartbeat()
        return
      }
      void store.pingPresence()
    }, 60_000)
  }
  /* const resolvedUsername computed(()=>{
    return profile.value.username;
  })*/
  const router = useRouter();
  const onSignOut = ()=>{
    store.signOut(router.push)
  }

  onMounted(() => {
    startPresenceHeartbeat()
  })

  onBeforeUnmount(() => {
    stopPresenceHeartbeat()
  })

  watch(
    () => [isLoggedIn.value, store.token],
    () => {
      startPresenceHeartbeat()
    }
  )

//}
const profileMenuItems = computed(() => [
  [
    { label: 'View profile', icon: 'i-lucide-user-round', to: profileLink.value },
    { label: 'Edit info', icon: 'i-lucide-pencil-line', to: '/profile' },
  ],
  [
    { label: 'Log out', icon: 'i-lucide-log-out', onSelect: onSignOut },
  ],
])

const items = computed(() => {
  const baseItems = [{
    label: 'Home',
    to: '/'
  }, {
    label: 'Tournaments',
    to: '/tournaments'
  }, {
    label: 'Leaderboard',
    to: '/leaderboard'
  }, {
    label: 'How to Play',
    to: '/how-to-play'
  }]

  if (!isLoggedIn.value) {
    return baseItems
  }

  return [...baseItems, {
    label: 'Friends',
    to: '/friends'
  }]
})

// Fix aria-hidden focus warning on mobile menu close
const headerRef = ref<HTMLElement | null>(null)

// Watch for aria-hidden being set on the header
onMounted(() => {
  const header = document.querySelector('header[data-slot="root"]')
  if (!header) return

  const observer = new MutationObserver((mutations) => {
    for (const mutation of mutations) {
      if (
        mutation.attributeName === 'aria-hidden' &&
        header.getAttribute('aria-hidden') === 'true'
      ) {
        const focused = header.querySelector(':focus') as HTMLElement | null
        focused?.blur()
      }
    }
  })

  observer.observe(header, { attributes: true })

  onBeforeUnmount(() => observer.disconnect())
})
</script>

<template>
  <UHeader>
    <template #left>
      <NuxtLink to="/" class="text-xl font-extrabold tracking-tight gradient-text">
        PongHub
      </NuxtLink>
    </template>

    <UNavigationMenu
      :items="items"
      variant="link"
    />

    <template #right>
      <UColorModeButton />

      <UDropdownMenu v-if="isLoggedIn" :items="profileMenuItems">
        <button class="inline-flex h-8 items-center gap-2 rounded-md px-3 text-sm bg-elevated/70 border border-default hover:bg-elevated transition-colors">
          <span class="hidden sm:inline text-sm font-medium">{{ headerUsername }}</span>
          <UAvatar :src="headerAvatarSrc" icon="i-lucide-user" size="xs" />
        </button>
      </UDropdownMenu>

      <UButton
        v-if="!isLoggedIn"
        icon="i-lucide-log-in"
        color="neutral"
        variant="ghost"
        to="/login"
        class="lg:hidden"
      />

      <UButton v-if="!isLoggedIn"
        label="Sign in"
        color="neutral"
        variant="outline"
        to="/login"
        class="hidden lg:inline-flex"
      />

      <UButton v-if="!isLoggedIn"
        label="Sign up"
        color="neutral"
        trailing-icon="i-lucide-arrow-right"
        class="hidden lg:inline-flex"
        to="/signup"
      />
    </template>

    <template #body>
      <UNavigationMenu
        :items="items"
        orientation="vertical"
        class="-mx-2.5"
      />

      <USeparator class="my-6" />

      <UButton v-if="!isLoggedIn"
        label="Sign in"
        color="neutral"
        variant="subtle"
        to="/login"
        block
        class="mb-3"
      />
      <UButton v-if="!isLoggedIn"
        label="Sign up"
        color="neutral"
        trailing-icon="i-lucide-arrow-right"
        to="/signup"
        block
      />
    </template>
  </UHeader>
</template>
