<script setup lang="ts">
definePageMeta({
  middleware: 'auth'
})
import { apiGetPublicUserProfile, type PublicUserProfile } from '../../services/users'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const SAFE_PROFILE_BACK_PATHS = new Set(['/friends', '/leaderboard', '/chat'])
const SAFE_PROFILE_BACK_CHAT_RE = /^\/chat\/\d+(\?.*)?$/
const SAFE_PROFILE_BACK_TOURNAMENT_RE = /^\/tournaments\/\d+(\?.*)?$/

const profileBackDest = computed(() => {
  const back = route.query.back
  if (typeof back === 'string') {
    if (
      SAFE_PROFILE_BACK_PATHS.has(back) ||
      SAFE_PROFILE_BACK_CHAT_RE.test(back) ||
      SAFE_PROFILE_BACK_TOURNAMENT_RE.test(back)
    ) return back
  }
  return '/friends'
})

const profileBackLabel = computed(() => {
  const dest = profileBackDest.value
  if (dest === '/leaderboard') return 'Leaderboard'
  if (dest.startsWith('/chat')) return 'Chat'
  if (dest.startsWith('/tournaments')) return 'Tournament'
  return 'Friends'
})

const isLoading = ref(true)
const errorMessage = ref('')
const profile = ref<PublicUserProfile | null>(null)

const viewedUserId = computed(() => {
  const rawId = Array.isArray(route.params.id) ? route.params.id[0] : route.params.id
  const parsed = Number(rawId)
  return Number.isFinite(parsed) ? parsed : -1
})

const isOwnProfile = computed(() => profile.value !== null && profile.value.id === userStore.getUser.id)
const displayName = computed(() => profile.value?.display_name || profile.value?.username || 'User profile')
const hasPresence = computed(() => profile.value?.is_online !== null)
const presenceLabel = computed(() => profile.value?.is_online ? 'Online' : 'Offline')
const hasBio = computed(() => Boolean(profile.value?.bio?.trim()))
const canMessage = computed(() => userStore.isLoggedIn && profile.value !== null && !isOwnProfile.value)

function formatLastSeen(value: string | null, isOnline: boolean | null): string {
  if (isOnline) return 'Online now'
  if (!value) return 'No recent activity'

  const lastSeenAt = new Date(value)
  const diffMs = Date.now() - lastSeenAt.getTime()

  if (!Number.isFinite(diffMs) || diffMs < 0) {
    return lastSeenAt.toLocaleString()
  }

  if (diffMs < 60_000) return 'Just now'

  const diffMinutes = Math.floor(diffMs / 60_000)
  if (diffMinutes < 60) {
    return `${diffMinutes} min${diffMinutes === 1 ? '' : 's'} ago`
  }

  const diffHours = Math.floor(diffMinutes / 60)
  if (diffHours < 24) {
    return `${diffHours} hour${diffHours === 1 ? '' : 's'} ago`
  }

  const diffDays = Math.floor(diffHours / 24)
  if (diffDays < 7) {
    return `${diffDays} day${diffDays === 1 ? '' : 's'} ago`
  }

  return lastSeenAt.toLocaleDateString()
}

async function loadProfile() {
  if (viewedUserId.value <= 0) {
    errorMessage.value = 'Invalid user id.'
    isLoading.value = false
    return
  }

  isLoading.value = true
  errorMessage.value = ''

  try {
    profile.value = await apiGetPublicUserProfile(viewedUserId.value)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'Could not load user profile.'
  } finally {
    isLoading.value = false
  }
}

onMounted(async () => {
  await userStore.retrievePersistedData()
  await loadProfile()
})

watch(viewedUserId, async () => {
  await loadProfile()
})
</script>

<template>
  <UPageHero
    :ui="{ container: 'flex flex-col lg:grid py-6 sm:py-8 lg:py-10 gap-5 sm:gap-y-6' }"
    title="Profile"
    description="View public profile details and recent presence for other players."
  >
    <template #top>
      <HeroBackground />
    </template>
  </UPageHero>

  <UContainer class="py-6 sm:py-8">
    <div class="max-w-3xl mx-auto">
      <div class="mb-4">
        <UButton
          icon="i-lucide-arrow-left"
          :label="profileBackLabel"
          color="neutral"
          variant="ghost"
          :to="profileBackDest"
        />
      </div>

      <UCard v-if="isLoading">
        <p class="text-sm text-muted">Loading profile...</p>
      </UCard>

      <UAlert
        v-else-if="errorMessage"
        color="error"
        variant="soft"
        icon="i-lucide-circle-alert"
        :title="errorMessage"
      />

      <UCard v-else-if="profile" class="overflow-hidden">
        <div class="flex flex-col gap-6 sm:flex-row sm:items-start sm:justify-between">
          <div class="flex items-start gap-4">
            <UAvatar :src="profile.avatar_url ?? DEFAULT_AVATAR" icon="i-lucide-user" size="3xl" />
            <div class="space-y-2">
              <div class="flex flex-wrap items-center gap-2">
                <h1 class="text-2xl font-semibold text-highlighted">{{ displayName }}</h1>
                <UBadge v-if="hasPresence" :color="profile.is_online ? 'success' : 'neutral'" variant="soft">
                  {{ presenceLabel }}
                </UBadge>
              </div>

              <p class="text-sm text-muted">@{{ profile.username }}</p>
              <p class="text-sm text-toned">
                {{ hasBio ? profile.bio : 'This player has not added a bio yet.' }}
              </p>
              <p v-if="hasPresence" class="text-xs text-muted">
                Last seen: {{ formatLastSeen(profile.last_seen_at, profile.is_online) }}
              </p>
            </div>
          </div>

          <div class="flex flex-wrap gap-2">
            <UButton
              v-if="isOwnProfile"
              label="Edit profile"
              icon="i-lucide-pencil-line"
              color="primary"
              variant="soft"
              to="/profile"
            />
            <UButton
              v-else-if="canMessage"
              label="Send message"
              icon="i-lucide-message-circle"
              color="primary"
              variant="soft"
              :to="{
                path: `/chat/${profile.id}`,
                query: {
                  username: profile.username,
                  avatar: profile.avatar_url ?? undefined
                }
              }"
            />
          </div>
        </div>
      </UCard>
    </div>
  </UContainer>
</template>
