<script setup lang="ts">
import BackendHealth from '~/components/BackendHealth.vue'
</script>

<template>
  <UFooter>
    <template #left>
      <p class="text-muted text-sm">
        © {{ new Date().getFullYear() }} PongHub
      </p>
    </template>

    <template #right>
      <div class="flex items-center justify-end gap-2 whitespace-nowrap text-sm text-muted">
        <BackendHealth class="whitespace-nowrap" />
        <span class="opacity-40">•</span>
        <NuxtLink to="/privacy" class="whitespace-nowrap hover:text-default transition-colors">Privacy Policy</NuxtLink>
        <span class="opacity-40">•</span>
        <NuxtLink to="/terms" class="whitespace-nowrap hover:text-default transition-colors">Terms of Service</NuxtLink>
      </div>
    </template>
  </UFooter>
</template>
