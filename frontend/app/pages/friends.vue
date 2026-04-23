<script setup lang="ts">
definePageMeta({
  middleware: 'auth'
})

import { apiSearchUsers, type PublicUserProfile } from '@/services/users'
import { useUserStore } from '@/stores/user'

type FriendUser = {
  id: number
  username: string
  display_name: string
  avatar_url: string | null
  last_seen_at: string | null
  is_online: boolean
}

type FriendsPayload = {
  friends: FriendUser[]
  incoming: FriendUser[]
  outgoing: FriendUser[]
}

const store = useUserStore()
const toast = useToast()

const isLoading = ref(true)
const activeActionKey = ref<string | null>(null)
const requestUsername = ref('')
const search = ref('')
const userSearchResults = ref<PublicUserProfile[]>([])
const isSearchingUsers = ref(false)
const userSearchError = ref<string | null>(null)

let requestSearchTimer: ReturnType<typeof setTimeout> | null = null
let latestSearchRequestId = 0

const friendsState = ref<FriendsPayload>({
  friends: [],
  incoming: [],
  outgoing: []
})

const normalizedSearch = computed(() => search.value.trim().toLowerCase())

const filteredFriends = computed(() => {
  if (!normalizedSearch.value) {
    return friendsState.value.friends
  }

  return friendsState.value.friends.filter((friend: FriendUser) => {
    const display = friend.display_name?.toLowerCase() || ''
    const username = friend.username?.toLowerCase() || ''
    return display.includes(normalizedSearch.value) || username.includes(normalizedSearch.value)
  })
})

const filteredIncoming = computed(() => {
  if (!normalizedSearch.value) {
    return friendsState.value.incoming
  }

  return friendsState.value.incoming.filter((friend: FriendUser) => {
    const display = friend.display_name?.toLowerCase() || ''
    const username = friend.username?.toLowerCase() || ''
    return display.includes(normalizedSearch.value) || username.includes(normalizedSearch.value)
  })
})

const filteredOutgoing = computed(() => {
  if (!normalizedSearch.value) {
    return friendsState.value.outgoing
  }

  return friendsState.value.outgoing.filter((friend: FriendUser) => {
    const display = friend.display_name?.toLowerCase() || ''
    const username = friend.username?.toLowerCase() || ''
    return display.includes(normalizedSearch.value) || username.includes(normalizedSearch.value)
  })
})

const totalRequests = computed(() => filteredIncoming.value.length + filteredOutgoing.value.length)

const knownUserStatuses = computed<Record<number, 'friend' | 'incoming' | 'outgoing'>>(() => {
  const statuses: Record<number, 'friend' | 'incoming' | 'outgoing'> = {}

  for (const friend of friendsState.value.friends) {
    statuses[friend.id] = 'friend'
  }

  for (const user of friendsState.value.incoming) {
    statuses[user.id] = 'incoming'
  }

  for (const user of friendsState.value.outgoing) {
    statuses[user.id] = 'outgoing'
  }

  return statuses
})

const shouldShowUserSearchResults = computed(() => {
  return requestUsername.value.trim().length >= 2
})

function presenceColor(isOnline: boolean) {
  return isOnline ? 'success' : 'neutral'
}

function presenceLabel(isOnline: boolean) {
  return isOnline ? 'Online' : 'Offline'
}

function relationshipLabel(status: 'friend' | 'incoming' | 'outgoing') {
  if (status === 'friend') return 'Already friends'
  if (status === 'incoming') return 'Requested you'
  return 'Request sent'
}

function relationshipColor(status: 'friend' | 'incoming' | 'outgoing') {
  if (status === 'friend') return 'success'
  if (status === 'incoming') return 'warning'
  return 'neutral'
}

function getAuthHeaders(contentTypeJson = false) {
  let headers: HeadersInit = {
    Authorization: `Token ${store.getToken}`
  }

  if (contentTypeJson) {
    headers = {
      ...headers,
      'Content-Type': 'application/json'
    }
  }

  return headers
}

async function loadFriends() {
  isLoading.value = true
  try {
    const response = await fetch('/api/v1/friends', {
      headers: getAuthHeaders(false)
    })

    if (!response.ok) {
      const message = await response.text()
      throw new Error(message || `Request failed with status ${response.status}`)
    }

    const data = await response.json() as FriendsPayload
    friendsState.value = {
      friends: data.friends || [],
      incoming: data.incoming || [],
      outgoing: data.outgoing || []
    }
  } catch (err) {
    toast.add({
      title: 'Could not load friends',
      description: err instanceof Error ? err.message : 'Try again in a moment.',
      color: 'error',
      duration: 6000
    })
  } finally {
    isLoading.value = false
  }
}

async function submitAction(
  action: 'request' | 'accept' | 'reject' | 'cancel' | 'remove',
  target: { user_id?: number; username?: string },
  successMessage: string
) {
  const keyTarget = target.user_id ? `id-${target.user_id}` : `username-${target.username}`
  activeActionKey.value = `${action}-${keyTarget}`

  try {
    const response = await fetch('/api/v1/friends', {
      method: 'POST',
      headers: getAuthHeaders(true),
      body: JSON.stringify({ action, ...target })
    })

    if (!response.ok) {
      let detail = `Request failed with status ${response.status}.`
      try {
        const errorData = await response.json()
        detail = errorData?.detail || errorData?.non_field_errors?.[0] || JSON.stringify(errorData)
      } catch {
        const text = await response.text()
        if (text) {
          detail = text
        }
      }

      throw new Error(detail)
    }

    toast.add({
      title: 'Friends updated',
      description: successMessage,
      color: 'success',
      duration: 4000
    })

    if (action === 'request') {
      requestUsername.value = ''
    }

    await loadFriends()
  } catch (err) {
    toast.add({
      title: 'Action failed',
      description: err instanceof Error ? err.message : 'Please try again.',
      color: 'error',
      duration: 6000
    })
  } finally {
    activeActionKey.value = null
  }
}

async function sendFriendRequest() {
  const username = requestUsername.value.trim()
  if (!username) {
    toast.add({
      title: 'Username required',
      description: 'Enter a username to send a friend request.',
      color: 'warning',
      duration: 4000
    })
    return
  }

  await submitAction('request', { username }, `Friend request sent to @${username}.`)
}

async function runUserSearch(query: string) {
  const trimmedQuery = query.trim()

  if (trimmedQuery.length < 2) {
    userSearchResults.value = []
    userSearchError.value = null
    isSearchingUsers.value = false
    return
  }

  const searchRequestId = ++latestSearchRequestId
  isSearchingUsers.value = true
  userSearchError.value = null

  try {
    const results = await apiSearchUsers(trimmedQuery, store.getToken)
    if (searchRequestId !== latestSearchRequestId) return
    userSearchResults.value = results
  } catch (err) {
    if (searchRequestId !== latestSearchRequestId) return
    userSearchResults.value = []
    userSearchError.value = err instanceof Error ? err.message : 'Could not search users.'
  } finally {
    if (searchRequestId === latestSearchRequestId) {
      isSearchingUsers.value = false
    }
  }
}

watch(requestUsername, (value) => {
  if (requestSearchTimer !== null) {
    clearTimeout(requestSearchTimer)
    requestSearchTimer = null
  }

  const trimmedValue = value.trim()
  if (trimmedValue.length < 2) {
    latestSearchRequestId += 1
    userSearchResults.value = []
    userSearchError.value = null
    isSearchingUsers.value = false
    return
  }

  requestSearchTimer = setTimeout(() => {
    void runUserSearch(value)
  }, 250)
})

onBeforeUnmount(() => {
  if (requestSearchTimer !== null) {
    clearTimeout(requestSearchTimer)
  }
})

onMounted(async () => {
  await loadFriends()
})
</script>

<template>
  <UPageHero
    :ui="{ container: 'flex flex-col lg:grid py-8 sm:py-10 lg:py-12 gap-6 sm:gap-y-8' }"
    title="Friends"
    description="Manage your friend list, send challenges, and see who's online."
  >
    <template #top>
      <HeroBackground />
    </template>
  </UPageHero>

  <UContainer class="py-8 sm:py-10">
    <div class="max-w-3xl mx-auto mb-4">
      <UButton
        icon="i-lucide-arrow-left"
        label="Back"
        color="neutral"
        variant="ghost"
        @click="$router.back()"
      />
    </div>

    <div class="max-w-3xl mx-auto flex flex-col gap-5">
      <div class="flex flex-col gap-3">
        <div class="flex gap-2">
          <UInput
            v-model="requestUsername"
            placeholder="Search users or add by exact username..."
            class="flex-1"
            icon="i-lucide-user-plus"
            @keyup.enter="sendFriendRequest"
          />
          <UButton
            label="Send Request"
            color="primary"
            icon="i-lucide-send"
            :loading="activeActionKey === `request-username-${requestUsername.trim()}`"
            :disabled="!requestUsername.trim()"
            @click="sendFriendRequest"
          />
        </div>

        <UCard v-if="shouldShowUserSearchResults">
          <template #header>
            <div class="flex items-center justify-between">
              <p class="font-semibold">People</p>
              <span v-if="isSearchingUsers" class="text-xs text-muted">Searching…</span>
            </div>
          </template>

          <div v-if="userSearchError" class="text-sm text-error">
            {{ userSearchError }}
          </div>

          <div v-else-if="userSearchResults.length" class="divide-y divide-default">
            <div
              v-for="user in userSearchResults"
              :key="`user-search-${user.id}`"
              class="flex items-center justify-between py-3 px-1 gap-4"
            >
              <div class="flex items-center gap-3 min-w-0">
                <UAvatar :src="user.avatar_url ?? ''" icon="i-lucide-user" size="md" />
                <div class="min-w-0">
                  <p class="font-medium text-sm truncate">
                    {{ user.display_name || user.username }}
                  </p>
                  <div class="flex flex-wrap items-center gap-2">
                    <p class="text-xs text-muted truncate">
                      @{{ user.username }}
                    </p>
                    <UBadge :color="presenceColor(user.is_online)" variant="soft" size="sm">
                      {{ presenceLabel(user.is_online) }}
                    </UBadge>
                    <UBadge
                      v-if="knownUserStatuses[user.id]"
                      :color="relationshipColor(knownUserStatuses[user.id])"
                      variant="soft"
                      size="sm"
                    >
                      {{ relationshipLabel(knownUserStatuses[user.id]) }}
                    </UBadge>
                  </div>
                </div>
              </div>

              <div class="flex items-center gap-2">
                <UButton
                  label="View profile"
                  color="neutral"
                  variant="ghost"
                  size="xs"
                  icon="i-lucide-user-round"
                  :to="`/users/${user.id}`"
                />
                <UButton
                  label="Add friend"
                  color="primary"
                  variant="soft"
                  size="xs"
                  icon="i-lucide-user-plus"
                  :loading="activeActionKey === `request-id-${user.id}`"
                  :disabled="!!activeActionKey || !!knownUserStatuses[user.id]"
                  @click="submitAction('request', { user_id: user.id }, `Friend request sent to @${user.username}.`)"
                />
              </div>
            </div>
          </div>

          <p v-else-if="!isSearchingUsers" class="text-sm text-muted">
            No users found for “{{ requestUsername.trim() }}”.
          </p>
        </UCard>
      </div>

      <UInput
        v-model="search"
        placeholder="Search friends..."
        icon="i-lucide-search"
      />

      <UCard v-if="isLoading">
        <p class="text-sm text-muted">Loading friends...</p>
      </UCard>

      <template v-else>
        <UCard>
          <template #header>
            <div class="flex items-center justify-between">
              <p class="font-semibold">Friends</p>
              <span class="text-xs text-muted">{{ filteredFriends.length }}</span>
            </div>
          </template>

          <div v-if="filteredFriends.length" class="divide-y divide-default">
            <div
              v-for="friend in filteredFriends"
              :key="`friend-${friend.id}`"
              class="flex items-center justify-between py-3 px-1"
            >
              <div class="flex items-center gap-3 min-w-0">
                <UAvatar :src="friend.avatar_url ?? ''" icon="i-lucide-user" size="md" />
                <div class="min-w-0">
                  <p class="font-medium text-sm truncate">
                    {{ friend.display_name || friend.username }}
                  </p>
                  <div class="flex flex-wrap items-center gap-2">
                    <p class="text-xs text-muted truncate">
                      @{{ friend.username }}
                    </p>
                    <UBadge :color="presenceColor(friend.is_online)" variant="soft" size="sm">
                      {{ presenceLabel(friend.is_online) }}
                    </UBadge>
                  </div>
                </div>
              </div>

              <div class="flex items-center gap-2">
                <UButton
                  label="View profile"
                  color="neutral"
                  variant="ghost"
                  size="xs"
                  icon="i-lucide-user-round"
                  :to="`/users/${friend.id}`"
                />
                <UButton
                  label="Send message"
                  color="neutral"
                  variant="soft"
                  size="xs"
                  icon="i-lucide-message-circle"
                  :to="{
                    path: `/chat/${friend.id}`,
                    query: {
                      username: friend.username,
                      avatar: friend.avatar_url ?? undefined
                    }
                  }"
                />
                <UButton
                  label="Remove"
                  color="neutral"
                  variant="ghost"
                  size="xs"
                  icon="i-lucide-user-minus"
                  :loading="activeActionKey === `remove-id-${friend.id}`"
                  :disabled="!!activeActionKey"
                  @click="submitAction('remove', { user_id: friend.id }, `Removed @${friend.username} from friends.`)"
                />
              </div>
            </div>
          </div>

          <p v-else class="text-sm text-muted">No friends found.</p>
        </UCard>

        <UCard>
          <template #header>
            <div class="flex items-center justify-between">
              <p class="font-semibold">Requests</p>
              <span class="text-xs text-muted">{{ totalRequests }}</span>
            </div>
          </template>

          <div class="space-y-4">
            <div v-if="filteredIncoming.length">
              <div class="flex items-center justify-between px-1">
                <p class="font-medium text-sm">Incoming requests</p>
                <span class="text-xs text-muted">{{ filteredIncoming.length }}</span>
              </div>

              <div class="divide-y divide-default mt-2">
                <div
                  v-for="request in filteredIncoming"
                  :key="`incoming-${request.id}`"
                  class="flex items-center justify-between gap-3 py-3 px-1"
                >
                  <div class="flex items-center gap-3 min-w-0">
                    <UAvatar :src="request.avatar_url ?? ''" icon="i-lucide-user" size="md" />
                    <div class="min-w-0">
                      <p class="font-medium text-sm truncate">
                        {{ request.display_name || request.username }}
                      </p>
                      <div class="flex flex-wrap items-center gap-2">
                        <p class="text-xs text-muted truncate">@{{ request.username }}</p>
                        <UBadge :color="presenceColor(request.is_online)" variant="soft" size="sm">
                          {{ presenceLabel(request.is_online) }}
                        </UBadge>
                      </div>
                    </div>
                  </div>

                  <div class="flex gap-2">
                    <UButton
                      label="View profile"
                      color="neutral"
                      variant="ghost"
                      size="xs"
                      icon="i-lucide-user-round"
                      :to="`/users/${request.id}`"
                    />
                    <UButton
                      label="Accept"
                      color="primary"
                      variant="soft"
                      size="xs"
                      icon="i-lucide-check"
                      :loading="activeActionKey === `accept-id-${request.id}`"
                      :disabled="!!activeActionKey"
                      @click="submitAction('accept', { user_id: request.id }, `Accepted @${request.username}.`)"
                    />
                    <UButton
                      label="Reject"
                      color="neutral"
                      variant="ghost"
                      size="xs"
                      icon="i-lucide-x"
                      :loading="activeActionKey === `reject-id-${request.id}`"
                      :disabled="!!activeActionKey"
                      @click="submitAction('reject', { user_id: request.id }, `Rejected @${request.username}.`)"
                    />
                  </div>
                </div>
              </div>
            </div>

            <div v-if="filteredOutgoing.length">
              <div class="flex items-center justify-between px-1">
                <p class="font-medium text-sm">Outgoing requests</p>
                <span class="text-xs text-muted">{{ filteredOutgoing.length }}</span>
              </div>

              <div class="divide-y divide-default mt-2">
                <div
                  v-for="request in filteredOutgoing"
                  :key="`outgoing-${request.id}`"
                  class="flex items-center justify-between py-3 px-1"
                >
                  <div class="flex items-center gap-3 min-w-0">
                    <UAvatar :src="request.avatar_url ?? ''" icon="i-lucide-user" size="md" />
                    <div class="min-w-0">
                      <p class="font-medium text-sm truncate">
                        {{ request.display_name || request.username }}
                      </p>
                      <div class="flex flex-wrap items-center gap-2">
                        <p class="text-xs text-muted truncate">@{{ request.username }}</p>
                        <UBadge :color="presenceColor(request.is_online)" variant="soft" size="sm">
                          {{ presenceLabel(request.is_online) }}
                        </UBadge>
                      </div>
                    </div>
                  </div>

                  <div class="flex gap-2">
                    <UButton
                      label="View profile"
                      color="neutral"
                      variant="ghost"
                      size="xs"
                      icon="i-lucide-user-round"
                      :to="`/users/${request.id}`"
                    />
                    <UButton
                      label="Cancel"
                      color="neutral"
                      variant="ghost"
                      size="xs"
                      icon="i-lucide-undo-2"
                      :loading="activeActionKey === `cancel-id-${request.id}`"
                      :disabled="!!activeActionKey"
                      @click="submitAction('cancel', { user_id: request.id }, `Canceled request to @${request.username}.`)"
                    />
                  </div>
                </div>
              </div>
            </div>

            <p v-if="!totalRequests" class="text-sm text-muted px-1">No requests.</p>
          </div>

        </UCard>
      </template>

    </div>
  </UContainer>
</template>
