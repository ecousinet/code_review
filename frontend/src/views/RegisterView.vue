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
    await auth.register(email.value, password.value)
    router.push('/dashboard')
  } catch (requestError) {
    const details = requestError.response?.data
    error.value = details ? Object.values(details).flat().join(' ') : 'Registration failed.'
  }
}
</script>

<template>
  <section class="card narrow">
    <h1>Register</h1>
    <form @submit.prevent="submit">
      <label>Email <input v-model="email" type="email" required /></label>
      <label>Password <input v-model="password" type="password" minlength="8" required /></label>
      <p v-if="error" class="error">{{ error }}</p>
      <button>Create account</button>
    </form>
    <p><RouterLink to="/login">Back to login</RouterLink></p>
  </section>
</template>

