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
  console.log("store.getUser.profile.avatarUrl", store.getUser.profile.avatarUrl)
const avatarSrc = ref<string | null> (store.getUser.profile.avatarUrl);
//new For
async function handleFileSubmit() {
  console.log(file)
  if (!file.value)
    return;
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
      alert("avatar upload success");
      const respData = await response.json();
      console.log("respData.avatar_url", respData.avatar_url)
      avatarSrc.value = respData.avatar_url;
      //store.setAvatarUrl(respData.avatar_url);
    }
    else
    {
    //  const respData = await response.json();
       //alert(`avatar upload fail ${response.status}`);
      console.log(response)
      alert(await response.text());
    }
  }
  catch (err)
  {
    //TODO: suppress
    console.error("error", err)
  }
}
function handleFileChange(event: Event) {
  const input = event.target as HTMLInputElement;
  if (event)
    file.value = input.files?.[0] ?? null;
  console.log(file.value);
}
const toast = useToast()

const schema = z.object({
  displayName: z.string().max(64, "Display name cannot have more than 64 characters")
  //TODO: add bio limits
})

type Schema = z.output<typeof schema>

async function onSubmit(payload : MouseEvent) {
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
    }
    else if (status === 400)
    {
      const responseData = await response.text();
      console.log("responseData", responseData);
    }
  }
  catch (err)
  {
    console.error("Signup fetch error", err)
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
        <UAvatar :src="avatarSrc ?? ''" size="3xl" icon="i-lucide-user" class="self-center" />

        <UFormField label="Avatar" class="w-full">
          <UInput @change="handleFileChange" type="file" class="w-full" />
        </UFormField>

        <UButton
          label="Upload Avatar"
          color="neutral"
          variant="outline"
          @click="handleFileSubmit"
          block
          icon="i-lucide-upload"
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
          label="Edit Profile"
          color="primary"
          variant="solid"
          block
          icon="i-lucide-pencil"
          @click="onSubmit"
        />
      </div>
    </UCard>
  </UContainer>
</template>
