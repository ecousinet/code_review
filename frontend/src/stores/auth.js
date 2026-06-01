import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import api from '../api'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const accessToken = ref(null)
  const refreshToken = ref(null)
  const isAuthenticated = computed(() => Boolean(accessToken.value))

  async function login(email, password) {
    const { data } = await api.post('/auth/login', { email, password })
    accessToken.value = data.access
    refreshToken.value = data.refresh
    await loadMe()
  }

  async function register(email, password) {
    await api.post('/auth/register', { email, password })
    await login(email, password)
  }

  async function loadMe() {
    const { data } = await api.get('/me')
    user.value = data
    return data
  }

  function logout() {
    user.value = null
    accessToken.value = null
    refreshToken.value = null
  }

  return { user, accessToken, refreshToken, isAuthenticated, login, register, loadMe, logout }
})
