<script setup lang="ts">
import * as z from 'zod'
import type { FormSubmitEvent } from '@nuxt/ui'
import { apiSignIn } from '@/services/user'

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

const route = useRoute()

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
  email: z.email('Invalid email'),
  password: z.string( { error: 'Password is missing' }).min(8, 'Must be at least 8 characters')
})

type Schema = z.output<typeof schema>

const redirectTarget = computed(() => {
  const redirect = route.query.redirect
  return typeof redirect === 'string' && redirect.startsWith('/') ? redirect : '/'
})

const toast = useAppToast()

async function onSubmit(payload: FormSubmitEvent<Schema>) {
  await apiSignIn(payload.data, redirectTarget.value, toast)
}
</script>

<template>
  <!-- OAuth providers intentionally hidden for evaluation. -->
  <UAuthForm
    :fields="fields"
    :schema="schema"
    title="Welcome back"
    icon="i-lucide-lock"
    @submit="onSubmit"
  >
    <template #description>
      <span class="block text-center">
        Don't have an account? <ULink to="/signup" class="text-primary font-medium">Sign up</ULink>.
      </span>
    </template>

    <!-- <template #password-hint>
      <ULink
        to="/"
        class="text-primary font-medium"
        tabindex="-1"
      >Forgot password?</ULink>
    </template> -->

    <template #footer>
      <span class="block text-center">
        By signing in, you agree to our <ULink to="/terms" class="text-primary font-medium">Terms of Service</ULink> and <ULink to="/privacy" class="text-primary font-medium">Privacy Policy</ULink>.
      </span>
    </template>
  </UAuthForm>
</template>
