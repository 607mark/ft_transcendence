<script setup lang="ts">
import * as z from 'zod'
import type { FormSubmitEvent } from '@nuxt/ui'
const router = useRouter()

import { useUserStore } from '@/stores/user'

// access the `store` variable anywhere in the component ✨
// const store = useUserStore();
// const isLoggedIn = computed(() => store.isLoggedIn);

definePageMeta({
  layout: 'auth'
})

useSeoMeta({
  title: 'Login',
  description: 'Login to your account to continue'
})

const toast = useToast()

const fields = [{
  name: 'email',
  type: 'text' as const,
  label: 'Email',
  placeholder: 'Enter your email',
  required: true
}, {
  name: 'password',
  label: 'Password',
  type: 'password' as const,
  placeholder: 'Enter your password'
}, {
  name: 'remember',
  label: 'Remember me',
  type: 'checkbox' as const
}]

const providers = [{
  label: 'Google',
  icon: 'i-simple-icons-google',
  onClick: () => {
    toast.add({ title: 'Google', description: 'Login with Google' })
  }
}, {
  label: 'GitHub',
  icon: 'i-simple-icons-github',
  onClick: () => {
    toast.add({ title: 'GitHub', description: 'Login with GitHub' })
  }
}]

const schema = z.object({
  email: z.email('Invalid email'),
  password: z.string().min(8, 'Must be at least 8 characters')
})

type Schema = z.output<typeof schema>

async function onSubmit(payload: FormSubmitEvent<Schema>) {
  try {
    const formData = payload.data;
    const response = await fetch("/api/v1/auth/login", {
      headers: {
        "Content-Type": "application/json",
      },
      method: "post",
      body: JSON.stringify(formData)
    });
    //console.log("response.status", response.status)
    const status = response.status;
    if (status === 200)
    {
      const responseData = await response.json();
      const store = useUserStore();
      store.signIn(responseData);
      router.push('/');
    }
    // todo: consider other status codes
    else if (status === 400)
    {
      const responseData = await response.json();
      const keys = Object.keys(responseData);
      if (keys.length)
      {
        const theKey = keys[0] ?? "";
        toast.add({
          title: "Couldn't login",
          description: responseData[theKey][0],
          //icon: 'i-lucide-calendar-days'
        })
      }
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
  <UAuthForm
    :fields="fields"
    :schema="schema"
    :providers="providers"
    title="Welcome back"
    icon="i-lucide-lock"
    @submit="onSubmit"
  >
    <template #description>
      Don't have an account? <ULink
        to="/signup"
        class="text-primary font-medium"
      >Sign up</ULink>.
    </template>

    <template #password-hint>
      <ULink
        to="/"
        class="text-primary font-medium"
        tabindex="-1"
      >Forgot password?</ULink>
    </template>

    <template #footer>
      By signing in, you agree to our <ULink
        to="/"
        class="text-primary font-medium"
      >Terms of Service</ULink>.
    </template>
  </UAuthForm>
</template>
