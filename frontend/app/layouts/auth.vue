<template>
  <div class="h-screen flex items-center justify-center px-4">
    <UButton
      icon="i-lucide-arrow-left"
      to="/"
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
