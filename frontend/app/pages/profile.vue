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
//import * as v from 'valibot'
//import type { FormSubmitEvent } from '@nuxt/ui'
const router = useRouter()

import { useUserStore } from '@/stores/user'

const store = useUserStore();
const formData = reactive({
  displayName: store.getUser.profile.display_name,
  bio: store.getUser.profile.bio,
  /*avatarUrl: store.getUser.profile.avatarUrl*/
});
const file = ref<File | null>(null)
const avatarCacheBuster = ref(Date.now())
const avatarSrc = computed(() => {
  const url = store.getUser.profile.avatarUrl

  if (!url) {
    return ''
  }

  const separator = url.includes('?') ? '&' : '?'
  return `${url}${separator}v=${avatarCacheBuster.value}`
})
const avatarInputKey = ref(0)
const isUploadingAvatar = ref(false)
const selectedAvatarName = computed(() => file.value?.name || '')
const profileUsername = computed(() => store.getUser.username || '')
//new For
async function handleFileSubmit() {
  if (!file.value) {
    toast.add({
      title: 'Choose an avatar first',
      description: 'Select an image file before uploading.',
      color: 'warning'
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
      console.log("respData.avatar_url", respData.avatar_url)
      store.setAvatarUrl(respData.avatar_url ?? '');
      await store.fetchProfile();
      avatarCacheBuster.value = Date.now()
      file.value = null
      avatarInputKey.value += 1
      toast.add({
        title: 'Avatar updated',
        description: 'Your new avatar was uploaded successfully.',
        color: 'success'
      })
    }
    else
    {
      const errorText = await response.text();
      console.log(response)
      toast.add({
        title: 'Upload failed',
        description: errorText || `Request failed with status ${response.status}.`,
        color: 'error'
      })
    }
  }
  catch (err)
  {
    //TODO: suppress
    console.error("error", err)
    toast.add({
      title: 'Network error',
      description: 'Unable to upload avatar right now. Try again in a moment.',
      color: 'error'
    })
  }
  finally
  {
    isUploadingAvatar.value = false
  }
}
function handleFileChange(event: Event) {
  const input = event.target as HTMLInputElement;
  if (event)
    file.value = input.files?.[0] ?? null;
  console.log(file.value);
}
const toast = useToast()
const isSavingProfile = ref(false)

const schema = z.object({
  displayName: z.string().max(64, "Display name cannot have more than 64 characters")
  //TODO: add bio limits
})

type Schema = z.output<typeof schema>

async function onSubmit() {
  isSavingProfile.value = true

  try {
    const response = await fetch("/api/v1/profile/me", {
      headers: {
        "Content-Type": "application/json",
        "Authorization": `TOKEN ${store.getToken}`,
      },
      method: "PATCH",
      body: JSON.stringify({
        bio: formData.bio,
        display_name: formData.displayName
      })
    });
    const status = response.status;
    if (status === 200)
    {
      const responseData = await response.json();
      const store = useUserStore();
      console.log("responseData", responseData);
      toast.add({
        title: 'Profile updated',
        description: 'Your changes were saved successfully.',
        color: 'success'
      })
    }
    else if (status === 400)
    {
      const responseData = await response.text();
      console.log("responseData", responseData);
      toast.add({
        title: 'Could not update profile',
        description: responseData || 'Please check your input and try again.',
        color: 'error'
      })
    }
    else
    {
      toast.add({
        title: 'Could not update profile',
        description: `Request failed with status ${status}.`,
        color: 'error'
      })
    }
  }
  catch (err)
  {
    console.error("Signup fetch error", err)
    toast.add({
      title: 'Network error',
      description: 'Unable to save your profile right now. Try again in a moment.',
      color: 'error'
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
    title="Profile"
    description="View and edit your profile, upload an avatar, and manage your account settings."
  >
    <template #top>
      <HeroBackground />
    </template>
  </UPageHero>

  <UContainer class="py-6 sm:py-8">
    <UCard class="max-w-lg mx-auto">
      <div class="flex flex-col items-stretch gap-4 py-3">
        <UAvatar :src="avatarSrc" size="3xl" icon="i-lucide-user" class="self-center" />

        <p class="text-center text-2xl sm:text-3xl font-bold text-highlighted">
          {{ profileUsername ? `@${profileUsername}` : 'Profile' }}
        </p>

        <UFormField label="Avatar" class="w-full">
          <UInput :key="avatarInputKey" @change="handleFileChange" type="file" class="w-full" />
        </UFormField>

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

        <UForm
          :schema="schema"
          :state="formData"
          title="Welcome back"
          class="w-full space-y-4"
        >
          <UFormField label="Display Name" name="display_name" class="w-full">
            <UInput v-model="formData.displayName" class="w-full" />
          </UFormField>

          <UFormField label="Bio" name="bio" class="w-full">
            <UTextarea v-model="formData.bio" class="w-full" />
          </UFormField>
        </UForm>

        <UButton
          :label="isSavingProfile ? 'Saving changes...' : 'Save changes'"
          color="primary"
          variant="solid"
          block
          icon="i-lucide-save"
          :loading="isSavingProfile"
          :disabled="isSavingProfile"
          @click="onSubmit"
        />
      </div>
    </UCard>
  </UContainer>
</template>
