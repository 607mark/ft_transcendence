<template>
  <div class="h-screen flex items-center justify-center px-4">
    <UButton
      icon="i-lucide-arrow-left"
      :to="route.path === '/signup' ? '/login' : '/'"
      color="neutral"
      variant="ghost"
      class="absolute left-8 top-8 z-10"
    />

    <UPageCard
      variant="subtle"
      class="max-w-sm w-full"
    >
      <slot />
    </UPageCard>
  </div>
</template>

<script setup lang="ts">
const route = useRoute()
</script>
