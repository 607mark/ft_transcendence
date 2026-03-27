<script setup lang="ts">
definePageMeta({
  middleware: 'auth'
})

const friends = ref([
  { name: 'Alice', status: 'Online' },
  { name: 'Bob', status: 'In Game' },
  { name: 'Charlie', status: 'Offline' },
])
</script>

<template>
    <UPageHero
    :ui="{ container: 'flex flex-col lg:grid py-10 sm:py-12 lg:py-16 gap-8 sm:gap-y-10' }"
    title="Friends"
    description="Manage your friend list, send challenges, and see who's online."
  >
    <template #top>
      <HeroBackground />
    </template>
  </UPageHero>

  <UContainer class="py-12">
    <div class="max-w-lg mx-auto flex flex-col gap-4">
      <div class="flex gap-2">
        <UInput placeholder="Search by username..." class="flex-1" icon="i-lucide-search" />
        <UButton label="Add Friend" color="primary" icon="i-lucide-user-plus" />
      </div>

      <UCard>
        <div class="divide-y divide-default">
          <div
            v-for="friend in friends"
            :key="friend.name"
            class="flex items-center justify-between py-3 px-1"
          >
            <div class="flex items-center gap-3">
              <UAvatar icon="i-lucide-user" size="md" />
              <div>
                <p class="font-medium text-sm">{{ friend.name }}</p>
                <p class="text-xs text-muted">{{ friend.status }}</p>
              </div>
            </div>
            <UButton label="Remove" color="neutral" variant="ghost" size="xs" icon="i-lucide-user-minus" />
          </div>
        </div>
      </UCard>
    </div>
  </UContainer>
</template>
