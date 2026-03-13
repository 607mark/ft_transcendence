<script setup lang="ts">
import * as z from 'zod'
import type { FormSubmitEvent } from '@nuxt/ui'
import { useUserStore } from '@/stores/user';
const router = useRouter();

definePageMeta({
  layout: 'auth'
})

useSeoMeta({
  title: 'Sign up',
  description: 'Create an account to get started'
})

const toast = useToast()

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
  username: z.string().min(1, 'Username is required'),
  email: z.email('Invalid email'),
  password: z.string().min(8, 'Must be at least 8 characters')
})

type Schema = z.output<typeof schema>

async function onSubmit(payload: FormSubmitEvent<Schema>) {
  console.log('Submitted', payload.data)
  
  try {
    const formData = payload.data;
    const response = await fetch("/api/v1/auth/signup", {
      headers: {
        "Content-Type": "application/json",
      },
      method: "post",
      body: JSON.stringify(formData)
    });
    //console.log("response.status", response.status)
    const status = response.status;
    if (status === 201)
    {
      const responseData = await response.json();
      //console.log("response data", responseData);
      const store = useUserStore();
      store.signIn(responseData);
      router.push('/');
    }
    else if (status === 400)
    {
      const responseData = await response.json();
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
    }
  }
  catch (err)
  {
    // TODO: suppress
    console.error("Signup fetch error", err)
  }
}

/*
function onSubmit(payload: FormSubmitEvent<Schema>) {

  //alert("meow")
  try {
    const formData = payload.data;
    console.log(1);
    fetch("/api/v1/auth/signup", {
      method: "post",
      body: JSON.stringify(formData)
    }).then((response)=>{
      return response.json();
    }).then((responseData)=>{
          console.log("response data", responseData);
    }).catch((err)=>{console.log(err)});
    console.log(2);

  }
  catch (err)
  {
    // TODO: suppress
    console.error("Signup fetch error", err)
  }
  console.log(3);
}
  */

</script>

<template>
  <UAuthForm
    :fields="fields"
    :schema="schema"
    :providers="providers"
    title="Create an account"
    :submit="{ label: 'Create account' }"
    @submit="onSubmit"
  >
    <template #description>
      Already have an account? <ULink
        to="/login"
        class="text-primary font-medium"
      >Login</ULink>.
    </template>

    <template #footer>
      By signing up, you agree to our <ULink
        to="/"
        class="text-primary font-medium"
      >Terms of Service</ULink>.
    </template>
  </UAuthForm>
</template>
