<script setup lang="ts">
import { useUserStore } from '@/stores/user';
  const store = useUserStore();
  const { profile } = storeToRefs(store)
  const username = computed(() => store.getUsername);
  const email = computed(() => store.getEmail);
</script>

<template>
  <UPageHero
    title="Profile"
    description="View and edit your profile, upload an avatar, and manage your account settings."
  >
    <template #top>
      <HeroBackground />
    </template>
  </UPageHero>

  <UContainer class="py-12">
    <UCard class="max-w-lg mx-auto">
      <div class="flex flex-col items-center gap-6 py-4">
        <UAvatar size="3xl" icon="i-lucide-user" />

        <div class="text-center">
          <p class="text-lg font-semibold">{{username}}</p>
          <p class="text-sm text-muted">{{email}}</p>
        </div>

        <div class="w-full flex flex-col gap-3">
          <UButton label="Edit Profile" color="primary" variant="solid" block icon="i-lucide-pencil" />
          <UButton label="Upload Avatar" color="neutral" variant="outline" block icon="i-lucide-upload" />
        </div>
      </div>
    </UCard>
  </UContainer>
</template>
