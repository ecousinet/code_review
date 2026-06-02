<script setup>
import { onMounted, ref } from 'vue'

import api, { fetchProfile, updateProfile } from '../api'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const score = ref(null)
const fullName = ref('')
const phone = ref('')
const profileMessage = ref('')
const profileError = ref('')

async function loadProfile() {
  auth.user = await fetchProfile()
  fullName.value = auth.user.full_name
  phone.value = auth.user.phone
}

async function submitProfile() {
  profileMessage.value = ''
  profileError.value = ''
  try {
    auth.user = await updateProfile({ fullName: fullName.value, phone: phone.value })
    fullName.value = auth.user.full_name
    phone.value = auth.user.phone
    profileMessage.value = 'Profile updated.'
  } catch (requestError) {
    const details = requestError.response?.data
    profileError.value = details ? Object.values(details).flat().join(' ') : 'Profile update failed.'
  }
}

onMounted(async () => {
  await loadProfile()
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
        <h2>Profile</h2>
        <form @submit.prevent="submitProfile">
          <label>Full name <input v-model="fullName" maxlength="255" /></label>
          <label>Phone number <input v-model="phone" maxlength="32" /></label>
          <p v-if="profileMessage">{{ profileMessage }}</p>
          <p v-if="profileError" class="error">{{ profileError }}</p>
          <button>Save profile</button>
        </form>
      </article>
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
