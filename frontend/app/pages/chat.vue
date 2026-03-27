<script setup lang="ts">
definePageMeta({
  middleware: 'auth'
})

const messages = ref([
  { from: 'Alice', text: 'Hey, want to play a game?', self: false },
  { from: 'You', text: 'Sure, let\'s go!', self: true },
])
const input = ref('')

function send() {
  if (!input.value.trim()) return
  messages.value.push({ from: 'You', text: input.value.trim(), self: true })
  input.value = ''
}
</script>

<template>
    <UPageHero
    :ui="{ container: 'flex flex-col lg:grid py-10 sm:py-12 lg:py-16 gap-8 sm:gap-y-10' }"
    title="Chat"
    description="Send messages to your friends directly."
  >
    <template #top>
      <HeroBackground />
    </template>
  </UPageHero>

  <UContainer class="py-12">
    <div class="max-w-lg mx-auto flex flex-col gap-4">
      <UCard>
        <!-- Messages -->
        <div class="flex flex-col gap-3 min-h-64 py-2">
          <div
            v-for="(msg, i) in messages"
            :key="i"
            class="flex"
            :class="msg.self ? 'justify-end' : 'justify-start'"
          >
            <div
              class="px-3 py-2 rounded-xl text-sm max-w-xs"
              :class="msg.self
                ? 'bg-primary text-white rounded-br-none'
                : 'bg-elevated text-default rounded-bl-none'"
            >
              <p class="text-xs text-muted mb-1" v-if="!msg.self">{{ msg.from }}</p>
              {{ msg.text }}
            </div>
          </div>
        </div>

        <!-- Input -->
        <template #footer>
          <form class="flex gap-2" @submit.prevent="send">
            <UInput v-model="input" placeholder="Type a message..." class="flex-1" />
            <UButton type="submit" label="Send" color="primary" icon="i-lucide-send" />
          </form>
        </template>
      </UCard>
    </div>
  </UContainer>
</template>
