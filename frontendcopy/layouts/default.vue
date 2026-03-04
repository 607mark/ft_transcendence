<script setup lang="ts">
import { ref } from 'vue'

interface NavLink {
  label: string
  to: string
}

const navLinks: NavLink[] = [
  { label: 'Home', to: '/' },
  { label: 'Leaderboard', to: '/leaderboard' },
  { label: 'How to Play', to: '/how-to-play' }
]

const mobileOpen = ref(false)
</script>

<template>
  <div class="min-h-screen flex flex-col bg-white">
    <!-- Header -->
      <header class="h-16 border-b border-subtle bg-white fixed top-0 left-0 right-0 z-50 flex items-center">
      <NuxtLink to="/" class="logo absolute md:left-8 left-1/2 md:translate-x-0 -translate-x-1/2 top-0 h-full flex items-center text-3xl font-extrabold">PongHub</NuxtLink>
      <div class="max-w-[1280px] mx-auto px-6 h-full flex items-center">
        <!-- centered container (keeps page content alignment) -->
      </div>

      <!-- Desktop Navigation pinned to viewport right (outside centered container) -->
      <nav class="desktop-only hidden md:flex items-center gap-8 absolute right-6 top-0 h-full">
        <NuxtLink
          v-for="link in navLinks"
          :key="link.to"
          :to="link.to"
          class="text-base text-gray-700 hover:text-gray-900 transition-colors font-medium"
        >
          {{ link.label }}
        </NuxtLink>
      </nav>

      <!-- Mobile Menu Button pinned to viewport right inside header -->
      <button
        type="button"
        class="mobile-only md:hidden p-2 text-gray-500 hover:text-gray-900 transition-colors absolute right-4 top-0 h-full flex items-center"
        @click="mobileOpen = !mobileOpen"
        :aria-expanded="mobileOpen"
        aria-label="Toggle menu"
      >
        <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
        </svg>
      </button>

      <!-- Mobile Navigation (mobile-only) -->
    </header>

    <!-- Mobile Navigation (mobile-only) placed after header so it appears below fixed header -->
    <nav
      v-if="mobileOpen"
      class="mobile-only md:hidden bg-white border-b border-subtle px-6 py-4 mt-16"
      aria-hidden="false"
    >
      <div class="flex flex-col gap-4">
        <NuxtLink
          v-for="link in navLinks"
          :key="link.to"
          :to="link.to"
          class="text-sm text-gray-600 hover:text-gray-900 transition-colors"
          active-class="!text-gray-900 font-medium"
          @click="mobileOpen = false"
        >
          {{ link.label }}
        </NuxtLink>
      </div>
    </nav>

    <!-- Main Content -->
      <main class="flex-1 pt-16">
      <div class="max-w-[1280px] mx-auto px-6 py-8">
        <slot />
      </div>
    </main>

    <!-- Footer (white area) -->
    <footer class="bg-white border-t border-subtle">
      <div class="max-w-[1280px] mx-auto px-6 py-6">
        <div class="flex flex-col sm:flex-row items-center justify-between gap-4">
          <p class="text-sm text-gray-500">© {{ new Date().getFullYear() }} PongHub</p>
          <nav class="mobile-only flex items-center gap-6">
            <NuxtLink v-for="link in navLinks" :key="link.to" :to="link.to" class="text-sm text-gray-500 hover:text-gray-900 transition-colors">{{ link.label }}</NuxtLink>
          </nav>
        </div>
      </div>
    </footer>

    <!-- Footer dark bar -->
    <div class="bg-gray-900 text-gray-200">
      <div class="max-w-[1280px] mx-auto px-6 py-3 text-xs flex items-center justify-center">
        <div class="flex items-center gap-3">
          <a href="#" class="opacity-80 hover:opacity-100">Privacy Policy</a>
          <span class="opacity-40">•</span>
          <a href="#" class="opacity-80 hover:opacity-100">Terms of Service</a>
          <span class="opacity-40">•</span>
          <span class="opacity-60">© {{ new Date().getFullYear() }} PongHub. All rights reserved.</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Active link indicator for desktop nav */
nav a.router-link-exact-active {
  color: #111827;
  font-weight: 500;
}

/* Logo gradient and sizing */
.logo {
  background: linear-gradient(90deg, #E12AFB 0%, #AD46FF 50%, #00B8DB 100%);
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
  color: transparent;
}
</style>
