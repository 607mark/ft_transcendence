<script setup lang="ts">
definePageMeta({
  middleware: 'auth'
})
</script>

<template>
  <UPageHero
    class="hidden lg:block"
    :ui="{ container: 'flex flex-col lg:grid py-8 sm:py-10 lg:py-12 gap-6 sm:gap-y-8' }"
    title="Chat"
    description="Choose a friend to open a direct conversation."
  >
    <template #top>
      <HeroBackground />
    </template>
  </UPageHero>

  <UContainer class="py-8 sm:py-10">
    <div class="max-w-xl mx-auto mb-4">
      <UButton
        icon="i-lucide-arrow-left"
        label="Back"
        color="neutral"
        variant="ghost"
        @click="$router.back()"
      />
    </div>

    <UCard class="max-w-xl mx-auto">
      <div class="flex flex-col gap-4 items-start">
        <p class="text-sm text-muted">
          Open <strong>Friends</strong> and click <strong>Send message</strong> next to a friend.
        </p>
        <UButton
          label="Go to Friends"
          to="/friends"
          color="primary"
          icon="i-lucide-users"
        />
      </div>
    </UCard>
  </UContainer>
</template>