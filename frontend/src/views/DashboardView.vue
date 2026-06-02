<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'

import api, { fetchAvatar, uploadAvatar } from '../api'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const score = ref(null)
const avatarFile = ref(null)
const avatarUrl = ref('')
const avatarError = ref('')

async function loadAvatar() {
  if (avatarUrl.value) URL.revokeObjectURL(avatarUrl.value)
  avatarUrl.value = ''
  if (auth.user?.has_avatar) {
    avatarUrl.value = URL.createObjectURL(await fetchAvatar())
  }
}

async function submitAvatar() {
  avatarError.value = ''
  try {
    auth.user = await uploadAvatar(avatarFile.value)
    await loadAvatar()
  } catch (requestError) {
    avatarError.value = requestError.response?.data?.file?.join(' ') || 'Avatar upload failed.'
  }
}

onMounted(async () => {
  await auth.loadMe()
  await loadAvatar()
  try {
    score.value = (await api.get('/banking/score')).data
  } catch (error) {
    if (error.response?.status !== 404) throw error
  }
})

onBeforeUnmount(() => {
  if (avatarUrl.value) URL.revokeObjectURL(avatarUrl.value)
})
</script>

<template>
  <section>
    <h1>Dashboard</h1>
    <div class="grid">
      <article class="card">
        <h2>Profile avatar</h2>
        <img v-if="avatarUrl" class="avatar" :src="avatarUrl" alt="Profile avatar" />
        <p v-else>No avatar uploaded.</p>
        <form @submit.prevent="submitAvatar">
          <label>Choose avatar <input type="file" accept="image/*" required @change="avatarFile = $event.target.files[0]" /></label>
          <p v-if="avatarError" class="error">{{ avatarError }}</p>
          <button>Upload avatar</button>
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
