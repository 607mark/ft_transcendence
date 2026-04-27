<script setup lang="ts">
import * as z from 'zod'
import type { FormSubmitEvent } from '@nuxt/ui'
//import { useUserStore } from '@/stores/user';
import { apiSignUp } from '@/services/user'
const route = useRoute()

definePageMeta({
  layout: 'auth'
})

useSeoMeta({
  title: 'Sign up',
  description: 'Create an account to get started'
})

const fields = [{
  name: 'username',
  type: 'text' as const,
  label: 'Username',
  placeholder: 'Enter your username'
}, {
  name: 'email',
  type: 'text' as const,
  label: 'Email',
  placeholder: 'Enter your email'
}, {
  name: 'password',
  label: 'Password',
  type: 'password' as const,
  placeholder: 'Enter your password'
}, {
  name: "passwordRepeat",
  type: "password" as const,
  label: "Repeat password",
  placeholder: "Confirm your password"
}]

// OAuth provider buttons are intentionally hidden for evaluation until
// the OAuth / 2FA flow is fully implemented.
// const toast = useAppToast()
// const providers = [{
//   label: 'Google',
//   icon: 'i-simple-icons-google',
//   onClick: () => {
//     toast.add({ title: 'Google', description: 'Login with Google' })
//   }
// }, {
//   label: 'GitHub',
//   icon: 'i-simple-icons-github',
//   onClick: () => {
//     toast.add({ title: 'GitHub', description: 'Login with GitHub' })
//   }
// }]

const schema = z.object({
  username: z.string( { error: 'Username is missing' }).min(1, 'Username is required').max(150, "Username is too long"),
  email: z.email('Invalid email'),
  password: z.string({
    error: 'Password is missing'
  }).min(8, 'Must be at least 8 characters').max(128, "Password is too long"),
  passwordRepeat: z.string({  error: 'Password is missing' })
}).refine((data) => data.password === data.passwordRepeat, {
  message: "Passwords do not match",
  path: ["passwordRepeat"]
})

type Schema = z.output<typeof schema>

const redirectTarget = computed(() => {
  const redirect = route.query.redirect
  return typeof redirect === 'string' && redirect.startsWith('/') ? redirect : '/'
})

const toast = useAppToast()

async function onSubmit(payload: FormSubmitEvent<Schema>) {
  //console.log('Submitted', payload.data)
  
  try {
    const formData = payload.data;
    await apiSignUp({
      username: formData.username,
      email: formData.email,
      password: formData.password
    }, redirectTarget.value, toast)
  }
  catch (err)
  {
    // TODO: suppress
    //console.error("Signup fetch error", err)
  }
}
</script>

<template>
  <!-- OAuth providers intentionally hidden for evaluation. -->
  <UAuthForm
    :fields="fields"
    :schema="schema"
    title="Create an account"
    :submit="{ label: 'Create account' }"
    @submit="onSubmit"
  >
    <template #description>
      <span class="block text-center">
        Already have an account? <ULink to="/login" class="text-primary font-medium">Login</ULink>.
      </span>
    </template>

    <template #footer>
      <span class="block text-center">
        By signing up, you agree to our <ULink to="/terms" class="text-primary font-medium">Terms of Service</ULink> and <ULink to="/privacy" class="text-primary font-medium">Privacy Policy</ULink>.
      </span>
    </template>
  </UAuthForm>
</template>
