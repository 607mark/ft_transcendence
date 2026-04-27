<script setup lang="ts">
definePageMeta({
  middleware: 'auth'
})




/*
    steps:
      1. fetch request to see if there is any data
      2. fill fetched data to the fields
      3. onSaveClick update the data to backend and save in global state
      ? separate call to upload avatar
*/


import * as z from 'zod'
import type { FormSubmitEvent } from '@nuxt/ui'
const router = useRouter()

import { useUserStore } from '@/stores/user'

const store = useUserStore();
const formData = reactive({
  displayName: store.getUser.profile.display_name || '',
  bio: store.getUser.profile.bio || '',
});
const file = ref<File | null>(null)
const avatarCacheBuster = ref(Date.now())
const AVATAR_MAX_SIZE_BYTES = 2 * 1024 * 1024
const AVATAR_MAX_DIMENSION = 1024
const AVATAR_ALLOWED_MIME_TYPES = ['image/png', 'image/jpeg', 'image/webp'] as const
const AVATAR_ALLOWED_EXTENSIONS = ['png', 'jpg', 'jpeg', 'webp'] as const

const avatarSrc = computed(() => {
  const url = store.getUser.profile.avatarUrl

  if (!url) {
    return DEFAULT_AVATAR
  }

  const separator = url.includes('?') ? '&' : '?'
  return `${url}${separator}v=${avatarCacheBuster.value}`
})
const avatarInputElement = ref<HTMLInputElement | null>(null)
const isUploadingAvatar = ref(false)
const isRemovingAvatar = ref(false)
const selectedAvatarName = computed(() => file.value?.name || '')
const profileUsername = computed(() => store.getUser.username || '')
const hasAvatar = computed(() => Boolean(store.getUser.profile.avatarUrl))

function resetSelectedAvatar() {
  file.value = null

  if (avatarInputElement.value) {
    avatarInputElement.value.value = ''
  }
}

function getFileExtension(name: string): string {
  const index = name.lastIndexOf('.')
  return index >= 0 ? name.slice(index + 1).toLowerCase() : ''
}

async function getImageDimensions(file: File): Promise<{ width: number, height: number }> {
  const objectUrl = URL.createObjectURL(file)

  try {
    const dimensions = await new Promise<{ width: number, height: number }>((resolve, reject) => {
      const image = new Image()

      image.onload = () => {
        resolve({ width: image.naturalWidth, height: image.naturalHeight })
      }

      image.onerror = () => {
        reject(new Error('Unable to read image dimensions.'))
      }

      image.src = objectUrl
    })

    return dimensions
  }
  finally {
    URL.revokeObjectURL(objectUrl)
  }
}

//new For
async function handleFileSubmit() {
  if (!file.value) {
    toast.add({
      title: 'Choose an avatar first',
      description: 'Select an image file before uploading.',
      color: 'warning',
      duration: 4000
    })
    return;
  }

  isUploadingAvatar.value = true

  const fd = new FormData()
  //const fd = {avatar:file.value}
  fd.append("avatar", file.value);
  try {
    const response = await fetch("/api/v1/profile/me", {
      method: "PATCH",
      headers: {
        "Authorization": `TOKEN ${store.getToken}`,
        //"Content-type": "multipart/form-data"
      },
      body: fd
    })
    if (response.status === 200)
    {
      const respData = await response.json();
      const nextAvatarUrl = respData?.profile?.avatar_url ?? ''
      store.setAvatarUrl(nextAvatarUrl);
      await store.fetchProfile();
      avatarCacheBuster.value = Date.now()
      resetSelectedAvatar()
      toast.add({
        title: 'Avatar updated',
        description: 'Your new avatar was uploaded successfully.',
        color: 'success',
        duration: 4000
      })
    }
    else
    {
      const errorText = await response.text();
      toast.add({
        title: 'Upload failed',
        description: errorText || `Request failed with status ${response.status}.`,
        color: 'error',
        duration: 6000
      })
    }
  }
  catch (err)
  {
    toast.add({
      title: 'Network error',
      description: 'Unable to upload avatar right now. Try again in a moment.',
      color: 'error',
      duration: 6000
    })
  }
  finally
  {
    isUploadingAvatar.value = false
  }
}
async function handleFileChange(event: Event) {
  const input = event.target as HTMLInputElement;
  avatarInputElement.value = input
  const selectedFile = input.files?.[0] ?? null

  if (!selectedFile) {
    file.value = null
    return
  }

  const extension = getFileExtension(selectedFile.name)
  const isMimeTypeAllowed = AVATAR_ALLOWED_MIME_TYPES.includes(selectedFile.type as typeof AVATAR_ALLOWED_MIME_TYPES[number])
  const isExtensionAllowed = AVATAR_ALLOWED_EXTENSIONS.includes(extension as typeof AVATAR_ALLOWED_EXTENSIONS[number])

  if (!isMimeTypeAllowed && !isExtensionAllowed) {
    resetSelectedAvatar()
    toast.add({
      title: 'Unsupported avatar format',
      description: 'Allowed formats are PNG, JPG/JPEG, and WEBP.',
      color: 'error',
      duration: 5000
    })
    return
  }

  if (selectedFile.size > AVATAR_MAX_SIZE_BYTES) {
    resetSelectedAvatar()
    toast.add({
      title: 'Avatar is too large',
      description: 'Avatar must be 2MB or smaller.',
      color: 'error',
      duration: 5000
    })
    return
  }

  try {
    const { width, height } = await getImageDimensions(selectedFile)

    if (width > AVATAR_MAX_DIMENSION || height > AVATAR_MAX_DIMENSION) {
      resetSelectedAvatar()
      toast.add({
        title: 'Avatar dimensions are too large',
        description: 'Avatar must be at most 1024x1024 pixels.',
        color: 'error',
        duration: 5000
      })
      return
    }

    file.value = selectedFile
  }
  catch {
    resetSelectedAvatar()
    toast.add({
      title: 'Invalid image file',
      description: 'Please choose a valid PNG, JPG/JPEG, or WEBP image.',
      color: 'error',
      duration: 5000
    })
  }
}

async function handleAvatarRemove() {
  if (!hasAvatar.value) {
    return
  }

  isRemovingAvatar.value = true

  try {
    const response = await fetch("/api/v1/profile/me", {
      headers: {
        "Content-Type": "application/json",
        "Authorization": `TOKEN ${store.getToken}`,
      },
      method: "PATCH",
      body: JSON.stringify({
        avatar: null
      })
    })

    if (response.status === 200) {
      store.setAvatarUrl('')
      await store.fetchProfile()
      avatarCacheBuster.value = Date.now()
      resetSelectedAvatar()
      toast.add({
        title: 'Avatar removed',
        description: 'Your avatar was removed successfully.',
        color: 'success',
        duration: 4000
      })
      return
    }

    const errorText = await response.text()
    toast.add({
      title: 'Could not remove avatar',
      description: errorText || `Request failed with status ${response.status}.`,
      color: 'error',
      duration: 6000
    })
  }
  catch {
    toast.add({
      title: 'Network error',
      description: 'Unable to remove avatar right now. Try again in a moment.',
      color: 'error',
      duration: 6000
    })
  }
  finally {
    isRemovingAvatar.value = false
  }
}

const toast = useAppToast()
const isSavingProfile = ref(false)

const schema = z.object({
  displayName: z
    .string()
    .max(64, "Display name cannot exceed 64 characters"),
  bio: z
    .string()
    .max(2000, "Bio cannot exceed 2000 characters")
})

type Schema = z.output<typeof schema>

async function onSubmit(payload: FormSubmitEvent<Schema>) {
  isSavingProfile.value = true

  try {
    const response = await fetch("/api/v1/profile/me", {
      headers: {
        "Content-Type": "application/json",
        "Authorization": `TOKEN ${store.getToken}`,
      },
      method: "PATCH",
      body: JSON.stringify({
        bio: payload.data.bio.trim() || null,
        display_name: payload.data.displayName.trim() || null
      })
    });
    const status = response.status;
    if (status === 200)
    {
      const responseData = await response.json();
      await store.fetchProfile();
      toast.add({
        title: 'Profile updated',
        description: 'Your changes were saved successfully.',
        color: 'success',
        duration: 4000
      })
    }
    else if (status === 400)
    {
      const errorText = await response.text();
      toast.add({
        title: 'Could not update profile',
        description: errorText || 'Please check your input and try again.',
        color: 'error',
        duration: 6000
      })
    }
    else
    {
      toast.add({
        title: 'Could not update profile',
        description: `Request failed with status ${status}.`,
        color: 'error',
        duration: 6000
      })
    }
  }
  catch (err)
  {
    toast.add({
      title: 'Network error',
      description: 'Unable to save your profile right now. Try again in a moment.',
      color: 'error',
      duration: 6000
    })
  }
  finally
  {
    isSavingProfile.value = false
  }
}
</script>

<template>
  <UPageHero
    :ui="{ container: 'flex flex-col lg:grid py-4 sm:py-6 lg:py-8 gap-4 sm:gap-y-6' }"
    title="Edit Profile"
    description="Update your profile details, avatar, and public bio."
  >
    <template #top>
      <HeroBackground />
    </template>
  </UPageHero>

  <UContainer class="py-6 sm:py-8">
    <div class="max-w-3xl mx-auto mb-4">
      <UButton
        icon="i-lucide-arrow-left"
        label="Back"
        color="neutral"
        variant="ghost"
        @click="router.back()"
      />
    </div>
    <div class="max-w-3xl mx-auto">
      <UCard class="max-w-lg mx-auto">
      <div class="flex flex-col items-stretch gap-4 py-3">
        <UAvatar :src="avatarSrc" size="3xl" icon="i-lucide-user" class="self-center" />

        <p class="text-center text-2xl sm:text-3xl font-bold text-highlighted">
          {{ profileUsername ? `@${profileUsername}` : 'Profile' }}
        </p>

        <UFormField label="Avatar" class="w-full">
          <UInput
            @change="handleFileChange"
            type="file"
            class="w-full"
            accept=".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp"
          />
        </UFormField>

        <p class="text-xs text-muted">
          Allowed: PNG, JPG/JPEG, WEBP. Max size 2MB. Max dimensions 1024x1024.
        </p>

        <p v-if="selectedAvatarName" class="text-xs text-muted">
          Selected: {{ selectedAvatarName }}
        </p>

        <UButton
          :label="isUploadingAvatar ? 'Uploading avatar...' : 'Upload avatar'"
          color="neutral"
          variant="outline"
          @click="handleFileSubmit"
          block
          icon="i-lucide-upload"
          :loading="isUploadingAvatar"
          :disabled="isUploadingAvatar || !file"
        />

        <UButton
          :label="isRemovingAvatar ? 'Removing avatar...' : 'Remove avatar'"
          color="error"
          variant="outline"
          @click="handleAvatarRemove"
          block
          icon="i-lucide-trash-2"
          :loading="isRemovingAvatar"
          :disabled="isRemovingAvatar || isUploadingAvatar || !hasAvatar"
        />

        <UForm
          :schema="schema"
          :state="formData"
          class="w-full space-y-4"
          @submit="onSubmit"
        >
          <UFormField label="Display Name" name="displayName" class="w-full">
            <template #hint>
              <div class="text-xs text-muted">
                {{ formData.displayName.length }} / 64
              </div>
            </template>
            <UInput 
              v-model="formData.displayName" 
              class="w-full"
              maxlength="64"
              placeholder="Enter your display name"
            />
          </UFormField>

          <UFormField label="Bio" name="bio" class="w-full">
            <template #hint>
              <div class="text-xs text-muted">
                {{ formData.bio.length }} / 2000
              </div>
            </template>
            <UTextarea 
              v-model="formData.bio" 
              class="w-full"
              maxlength="2000"
              placeholder="Tell us about yourself"
            />
          </UFormField>

          <UButton
            type="submit"
            :label="isSavingProfile ? 'Saving changes...' : 'Save changes'"
            color="primary"
            variant="solid"
            block
            icon="i-lucide-save"
            :loading="isSavingProfile"
            :disabled="isSavingProfile"
          />
        </UForm>
      </div>
      </UCard>
    </div>
  </UContainer>
</template>
