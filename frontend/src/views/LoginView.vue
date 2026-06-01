<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()
const email = ref('')
const password = ref('')
const error = ref('')

async function submit() {
  error.value = ''
  try {
    await auth.login(email.value, password.value)
    router.push('/dashboard')
  } catch {
    error.value = 'Login failed. Check your credentials.'
  }
}
</script>

<template>
  <section class="card narrow">
    <h1>Log in</h1>
    <form @submit.prevent="submit">
      <label>Email <input v-model="email" type="email" required /></label>
      <label>Password <input v-model="password" type="password" required /></label>
      <p v-if="error" class="error">{{ error }}</p>
      <button>Log in</button>
    </form>
    <p><RouterLink to="/register">Create an account</RouterLink></p>
  </section>
</template>

