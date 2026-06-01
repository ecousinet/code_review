<script setup>
import { onMounted, ref } from 'vue'

import api from '../api'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const score = ref(null)

onMounted(async () => {
  await auth.loadMe()
  try {
    score.value = (await api.get('/banking/score')).data
  } catch (error) {
    if (error.response?.status !== 404) throw error
  }
})
</script>

<template>
  <section>
    <h1>Dashboard</h1>
    <div class="grid">
      <article class="card">
        <h2>KYC status</h2>
        <p>{{ auth.user?.kyc_application.status }}</p>
        <p v-if="auth.user?.kyc_application.rejection_reason" class="error">
          {{ auth.user.kyc_application.rejection_reason }}
        </p>
        <RouterLink to="/kyc">Manage identity document</RouterLink>
      </article>
      <article class="card">
        <h2>Banking score</h2>
        <p>{{ score ? `${score.score_band} (${score.score}/100)` : 'No score yet' }}</p>
        <RouterLink to="/banking">Manage banking connection</RouterLink>
      </article>
    </div>
  </section>
</template>

