<script setup lang="ts">
</script>

<template>
  <UFooter>
    <template #left>
      <p class="text-muted text-sm">
        © {{ new Date().getFullYear() }} PongHub
      </p>
    </template>

    <template #right>
      <div class="flex items-center gap-3 text-sm text-muted">
        <NuxtLink to="/privacy" class="hover:text-default transition-colors">Privacy Policy</NuxtLink>
        <span class="opacity-40">•</span>
        <NuxtLink to="/terms" class="hover:text-default transition-colors">Terms of Service</NuxtLink>
        <span class="opacity-40">•</span>
        <span>© {{ new Date().getFullYear() }} PongHub. All rights reserved.</span>
      </div>
    </template>
  </UFooter>
</template>
