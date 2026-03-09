<script setup lang="ts">
import { computed } from 'vue';
import { useUserStore } from '@/stores/user';

//mounted()
//{
  const store = useUserStore();
  const { profile } = storeToRefs(store)
  const isLoggedIn = computed(() => store.profile.id != -1);
  /* const resolvedUsername computed(()=>{
    return profile.value.username;
  })*/

//}
const items = [{
  label: 'Home',
  to: '/'
}, {
  label: 'Leaderboard',
  to: '/leaderboard'
}, {
  label: 'How to Play',
  to: '/how-to-play'
}, {
  label: 'Profile',
  to: '/profile'
}, {
  label: 'Friends',
  to: '/friends'
}, {
  label: 'Chat',
  to: '/chat'
}]
</script>

<template>
  <UHeader>
    <template #left>
      <NuxtLink to="/" class="text-xl font-extrabold tracking-tight gradient-text">
        PongHub
      </NuxtLink>
    </template>

    <UNavigationMenu
      :items="items"
      variant="link"
    />

    <template #right>
      <UColorModeButton />

      <UButton
        icon="i-lucide-log-in"
        color="neutral"
        variant="ghost"
        to="/login"
        class="lg:hidden"
      />

      <UButton v-if="!isLoggedIn"
        label="Sign in"
        color="neutral"
        variant="outline"
        to="/login"
        class="hidden lg:inline-flex"
      />

      <UButton v-if="!isLoggedIn"
        label="Sign up"
        color="neutral"
        trailing-icon="i-lucide-arrow-right"
        class="hidden lg:inline-flex"
        to="/signup"
      />
    </template>

    <template #body>
      <UNavigationMenu
        :items="items"
        orientation="vertical"
        class="-mx-2.5"
      />

      <USeparator class="my-6" />

      <UButton v-if="!isLoggedIn"
        label="Sign in"
        color="neutral"
        variant="subtle"
        to="/login"
        block
        class="mb-3"
      />
      <UButton v-if="!isLoggedIn"
        label="Sign up"
        color="neutral"
        trailing-icon="i-lucide-arrow-right"
        to="/signup"
        block
      />
    </template>
  </UHeader>
</template>
