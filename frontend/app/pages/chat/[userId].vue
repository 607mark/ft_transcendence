<script setup lang="ts">
definePageMeta({
  middleware: 'auth'
})

import { useUserStore } from '@/stores/user'

type ChatMessage = {
  id: number
  thread_id: number
  sender: {
    id: number
    username: string
  }
  content: string
  created_at: string
}

type ChatGetResponse = {
  thread_id: number | null
  messages: ChatMessage[]
}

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

const route = useRoute()
const router = useRouter()
const store = useUserStore()
const toast = useAppToast()

const messagesContainer = ref<HTMLElement | null>(null)
const draftInput = ref<any>(null)

const threadId = ref<number | null>(null)
const messages = ref<ChatMessage[]>([])
const draft = ref('')
const isLoading = ref(true)
const isSending = ref(false)
const targetUsername = ref('')
const targetAvatarUrl = ref(DEFAULT_AVATAR)
const targetIsOnline = ref<boolean | null>(null)
const targetLastSeenAt = ref<string | null>(null)
const hasInitialAutoScroll = ref(false)
let pollTimer: ReturnType<typeof setInterval> | null = null

const targetUserId = computed(() => Number(route.params.userId))
const isValidTarget = computed(() => Number.isInteger(targetUserId.value) && targetUserId.value > 0)
const chatBackPath = computed(() => route.fullPath || `/chat/${targetUserId.value}`)
const targetLabel = computed(() => {
  if (targetUsername.value.trim().length) {
    return `@${targetUsername.value.trim()}`
  }

  return `User #${targetUserId.value}`
})
const myUserId = computed(() => store.user.id)
const remainingChars = computed(() => 280 - draft.value.length)
const targetPresence = computed(() => {
  if (targetIsOnline.value === true) {
    return 'Online'
  }

  if (targetLastSeenAt.value) {
    const parsed = new Date(targetLastSeenAt.value)
    if (!Number.isNaN(parsed.getTime())) {
      return `Last seen ${parsed.toLocaleString()}`
    }
  }

  if (targetIsOnline.value === false) {
    return 'Offline'
  }

  return 'Status unavailable'
})
const canSend = computed(() => {
  const content = draft.value.trim()
  return !isSending.value && content.length > 0 && content.length <= 280
})

function authHeaders(contentTypeJson = false): HeadersInit {
  const headers: HeadersInit = {
    Authorization: `Token ${store.getToken}`
  }

  if (contentTypeJson) {
    return {
      ...headers,
      'Content-Type': 'application/json'
    }
  }

  return headers
}

function parseErrorDetail(data: any, status: number): string {
  if (!data) {
    return `Request failed with status ${status}.`
  }

  if (typeof data.detail === 'string') {
    return data.detail
  }

  if (Array.isArray(data.user_id) && data.user_id[0]) {
    return data.user_id[0]
  }

  if (Array.isArray(data.content) && data.content[0]) {
    return data.content[0]
  }

  return `Request failed with status ${status}.`
}

async function resolveTargetUser() {
  const queryUsername = route.query.username
  const queryAvatar = route.query.avatar

  if (typeof queryUsername === 'string' && queryUsername.trim().length) {
    targetUsername.value = queryUsername.trim()
  }

  if (typeof queryAvatar === 'string' && queryAvatar.trim().length) {
    targetAvatarUrl.value = queryAvatar.trim()
  }

  try {
    const response = await fetch('/api/v1/friends', {
      headers: authHeaders(false)
    })

    if (!response.ok) {
      return
    }

    const data = await response.json() as FriendsPayload
    const everyone = [...(data.friends || []), ...(data.incoming || []), ...(data.outgoing || [])]
    const match = everyone.find((entry) => entry.id === targetUserId.value)

    if (!match) {
      return
    }

    targetUsername.value = match.username || targetUsername.value
    targetAvatarUrl.value = match.avatar_url || targetAvatarUrl.value
    targetIsOnline.value = match.is_online
    targetLastSeenAt.value = match.last_seen_at
  } catch {
    // Ignore friend lookup errors; chat can still work with fallback label.
  }
}

function handleVisibilityOrFocusRefresh() {
  if (document.visibilityState === 'visible' && !isSending.value) {
    resolveTargetUser()
    loadMessages(false)
  }
}

async function scrollToBottom() {
  await nextTick()
  if (!messagesContainer.value) {
    return
  }

  messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
}

function focusDraftInput() {
  nextTick(() => {
    const inputRef = draftInput.value as any
    const candidate = inputRef?.$el ?? inputRef
    const textarea = candidate?.querySelector?.('textarea') as HTMLTextAreaElement | undefined

    if (textarea) {
      textarea.focus()
      return
    }

    if (typeof inputRef?.focus === 'function') {
      inputRef.focus()
    }
  })
}

function ensureInitialBottomAnchor() {
  if (hasInitialAutoScroll.value) {
    return
  }

  hasInitialAutoScroll.value = true
  void scrollToBottom()

  // Keep the initial position pinned to bottom while UI settles.
  setTimeout(() => { void scrollToBottom() }, 80)
  setTimeout(() => { void scrollToBottom() }, 240)
}

async function loadMessages(showError = true) {
  if (!isValidTarget.value) {
    return
  }

  if (showError) {
    isLoading.value = true
  }

  try {
    const response = await fetch(`/api/v1/messages?user_id=${targetUserId.value}`, {
      headers: authHeaders(false)
    })

    if (!response.ok) {
      let detail = `Request failed with status ${response.status}.`
      try {
        const errorData = await response.json()
        detail = parseErrorDetail(errorData, response.status)
      } catch {
        // Ignore JSON parse errors and keep fallback message.
      }
      throw new Error(detail)
    }

    const data = await response.json() as ChatGetResponse
    threadId.value = data.thread_id
    messages.value = data.messages || []

    if (!hasInitialAutoScroll.value) {
      ensureInitialBottomAnchor()
    } else {
      await scrollToBottom()
    }
  } catch (err) {
    if (showError) {
      toast.add({
        title: 'Could not load chat',
        description: err instanceof Error ? err.message : 'Try again in a moment.',
        color: 'error',
        duration: 6000
      })
    }
  } finally {
    if (showError) {
      isLoading.value = false
    }
  }
}

async function sendMessage() {
  const content = draft.value.trim()
  if (!content) {
    return
  }

  if (content.length > 280) {
    toast.add({
      title: 'Message is too long',
      description: 'Messages can have up to 280 characters.',
      color: 'warning',
      duration: 4000
    })
    return
  }

  if (!isValidTarget.value) {
    return
  }

  isSending.value = true
  try {
    const response = await fetch('/api/v1/messages', {
      method: 'POST',
      headers: authHeaders(true),
      body: JSON.stringify({
        user_id: targetUserId.value,
        content
      })
    })

    if (!response.ok) {
      let detail = `Request failed with status ${response.status}.`
      try {
        const errorData = await response.json()
        detail = parseErrorDetail(errorData, response.status)
      } catch {
        // Ignore JSON parse errors and keep fallback message.
      }
      throw new Error(detail)
    }

    const createdMessage = await response.json() as ChatMessage
    draft.value = ''
    threadId.value = createdMessage.thread_id
    messages.value.push(createdMessage)
    await scrollToBottom()
    focusDraftInput()
  } catch (err) {
    toast.add({
      title: 'Could not send message',
      description: err instanceof Error ? err.message : 'Try again in a moment.',
      color: 'error',
      duration: 6000
    })
  } finally {
    isSending.value = false
    focusDraftInput()
  }
}

onMounted(async () => {
  if (!isValidTarget.value) {
    toast.add({
      title: 'Invalid chat target',
      description: 'Choose a valid user to start chatting.',
      color: 'warning',
      duration: 5000
    })
    await router.replace('/chat')
    return
  }

  await resolveTargetUser()

  await loadMessages(true)
  focusDraftInput()

  pollTimer = setInterval(() => {
    if (!isSending.value) {
      resolveTargetUser()
      loadMessages(false)
    }
  }, 5000)

  document.addEventListener('visibilitychange', handleVisibilityOrFocusRefresh)
  window.addEventListener('focus', handleVisibilityOrFocusRefresh)
})

onBeforeUnmount(() => {
  if (pollTimer) {
    clearInterval(pollTimer)
  }

  document.removeEventListener('visibilitychange', handleVisibilityOrFocusRefresh)
  window.removeEventListener('focus', handleVisibilityOrFocusRefresh)
})
</script>

<template>
  <UPageHero
    class="hidden lg:block"
    :ui="{ container: 'flex flex-col lg:grid py-6 sm:py-8 lg:py-10 gap-4 sm:gap-y-6' }"
    title="Chat"
    :description="`Conversation with ${targetLabel}`"
  >
    <template #top>
      <HeroBackground />
    </template>
  </UPageHero>

  <UContainer class="py-6 sm:py-8">
    <div class="max-w-3xl mx-auto mb-4">
      <UButton
        icon="i-lucide-arrow-left"
        label="Chat"
        color="neutral"
        variant="ghost"
        to="/chat"
      />
    </div>

    <UCard class="max-w-3xl mx-auto">
      <template #header>
        <div class="flex items-center gap-3 min-w-0">
          <UAvatar :src="targetAvatarUrl" icon="i-lucide-user" size="md" />

          <div class="min-w-0">
            <NuxtLink
              :to="{ path: `/users/${targetUserId}`, query: { back: chatBackPath } }"
              class="font-semibold text-base hover:underline"
            >
              {{ targetLabel }}
            </NuxtLink>
            <p class="text-xs text-muted">{{ targetPresence }}</p>
            <!-- <p class="text-xs text-muted/80">{{ threadId ? `Thread #${threadId}` : 'New conversation' }}</p> -->
            </div>
          </div>
      </template>

      <div
        ref="messagesContainer"
        class="h-[50vh] min-h-64 lg:h-[34vh] overflow-y-auto flex flex-col gap-3 py-2"
      >
        <template v-if="isLoading">
          <p class="text-sm text-muted">Loading messages...</p>
        </template>

        <template v-else-if="messages.length === 0">
          <p class="text-sm text-muted">No messages yet. Say hello.</p>
        </template>

        <template v-else>
          <div
            v-for="message in messages"
            :key="message.id"
            class="flex"
            :class="message.sender.id === myUserId ? 'justify-end' : 'justify-start'"
          >
            <div
              class="px-3 py-2 rounded-xl text-sm max-w-[80%]"
              :class="message.sender.id === myUserId
                ? 'bg-primary text-white rounded-br-none'
                : 'bg-elevated text-default rounded-bl-none'"
            >
              <NuxtLink
                v-if="message.sender.id !== myUserId"
                :to="{ path: `/users/${message.sender.id}`, query: { back: chatBackPath } }"
                class="text-xs text-muted mb-1 block hover:underline"
              >
                @{{ message.sender.username }}
              </NuxtLink>
              <p class="whitespace-pre-wrap break-words">{{ message.content }}</p>
              <p class="text-[10px] opacity-70 mt-1">{{ new Date(message.created_at).toLocaleTimeString() }}</p>
            </div>
          </div>
        </template>
      </div>

      <template #footer>
        <form class="flex flex-col gap-2" @submit.prevent="sendMessage">
          <UTextarea
            ref="draftInput"
            v-model="draft"
            :maxrows="4"
            autoresize
            placeholder="Type your message..."
            @keydown.enter.exact.prevent="sendMessage"
          />

          <div class="flex items-center justify-between">
            <span class="text-xs" :class="remainingChars < 0 ? 'text-error' : 'text-muted'">
              {{ remainingChars }} characters left
            </span>

            <UButton
              type="submit"
              label="Send"
              color="primary"
              icon="i-lucide-send"
              :loading="isSending"
              :disabled="!canSend"
            />
          </div>
        </form>
      </template>
    </UCard>
  </UContainer>
</template>
