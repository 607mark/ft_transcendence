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
          <p class="text-lg font-semibold">Your Name</p>
          <p class="text-sm text-muted">your@email.com</p>
        </div>

        <div class="w-full flex flex-col gap-3">
          <UButton label="Edit Profile" color="primary" variant="solid" block icon="i-lucide-pencil" />
          <UButton label="Upload Avatar" color="neutral" variant="outline" block icon="i-lucide-upload" />
        </div>
      </div>
    </UCard>
  </UContainer>
</template>
