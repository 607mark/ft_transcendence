<script setup lang="ts">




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
/*
  email: z.email('Invalid email'),
  password: z.string().min(8, 'Must be at least 8 characters')
*/
  displayName: z.string().max(64, "Display name cannot have more than 64 characters")
})

type Schema = z.output<typeof schema>

async function onSubmit(payload : MouseEvent) {
  try {
    //const formData = payload.data;
/*

*/
    //console.log(formData.bio, formData.displayName)
    //
    const response = await fetch("/api/v1/profile/me", {
      headers: {
        //"Content-Type": "application/x-www-form-urlencoded",
        "Content-Type": "application/json",
        "Authorization": `TOKEN ${store.getToken}`,
      },
      method: "PATCH",
      body: JSON.stringify({
        bio: formData.bio,
        display_name: formData.displayName
      })
    });
    //console.log("response.status", response.status)
    const status = response.status;
    if (status === 200)
    {
      const responseData = await response.json();
      const store = useUserStore();
      console.log("responseData", responseData);
      //store.signIn(responseData);
      //router.push('/');
    }
    else if (status === 400)
    {
      const responseData = await response.text();
      console.log("responseData", responseData);
      /*
      const keys = Object.keys(responseData);
      if (keys.length)
      {
        const theKey = keys[0] ?? "";
        toast.add({
          title: "Couldn't singup",
          description: responseData[theKey][0],
          //icon: 'i-lucide-calendar-days'
        })
      }
      */
    }
  }
  catch (err)
  {
    // TODO: suppress
    console.error("Signup fetch error", err)
  }
  //goToPage()
  //console.log('Submitted', payload)
}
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
        <!-- icon="i-lucide-user" -->
        <UAvatar :src="avatarSrc ?? ''" size="3xl"  />
        <UForm
          :schema="schema"
          :state="formData"
          title="Welcome back"
          icon="i-lucide-lock"
        >
        <!--
          :fields="fields"
          :schema="schema"
          :providers="providers"
        -->
          <UFormField label="Display Name" name="display_name">
            <UInput v-model="formData.displayName" />
          </UFormField>

          <UFormField label="Bio" name="bio">
            <UInput v-model="formData.bio" />
          </UFormField>
<!--          <UFormField label="Avatar" name="file">
            
          </UFormField>-->
        </UForm>
        <UInput @change="handleFileChange" type="file"/>
        <!--
        <div class="text-center">
          <input type="text" v-model="some"></input>
          <p class="text-lg font-semibold">{{username}}</p>
          <p class="text-sm text-muted">{{email}}</p>
          <p class="text-sm text-muted">{{ computedSome }}</p>
        </div>
          -->

        <div class="w-full flex flex-col gap-3">
          <UButton label="Edit Profile" color="primary" variant="solid" block icon="i-lucide-pencil" @click="onSubmit"/>
          <UButton label="Upload Avatar" color="neutral" variant="outline" @click="handleFileSubmit" block icon="i-lucide-upload" />
        </div>
      </div>
    </UCard>
  </UContainer>
</template>
