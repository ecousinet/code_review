<script setup>
import { useRouter } from 'vue-router'

import { useAuthStore } from './stores/auth'

const auth = useAuthStore()
const router = useRouter()

function logout() {
  auth.logout()
  router.push('/login')
}
</script>

<template>
  <header>
    <strong>Dummy KYC</strong>
    <nav v-if="auth.isAuthenticated">
      <RouterLink to="/dashboard">Dashboard</RouterLink>
      <RouterLink to="/kyc">KYC</RouterLink>
      <RouterLink to="/banking">Banking</RouterLink>
      <button class="link-button" @click="logout">Log out</button>
    </nav>
  </header>
  <main>
    <RouterView />
  </main>
</template>

