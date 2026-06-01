<script setup>
import { onMounted, ref } from 'vue'

import api from '../api'

const provider = ref('Demo Bank')
const username = ref('')
const password = ref('')
const transactions = ref([])
const score = ref(null)
const error = ref('')

async function load() {
  transactions.value = (await api.get('/banking/transactions')).data
  try {
    score.value = (await api.get('/banking/score')).data
  } catch (requestError) {
    if (requestError.response?.status !== 404) throw requestError
  }
}

async function connect() {
  error.value = ''
  try {
    score.value = (
      await api.post('/banking/connect', {
        provider: provider.value,
        credentials: { username: username.value, password: password.value },
      })
    ).data
    username.value = ''
    password.value = ''
    await load()
  } catch {
    error.value = 'Connection failed. Provide dummy credentials.'
  }
}

onMounted(load)
</script>

<template>
  <section>
    <h1>Open banking</h1>
    <article class="card">
      <h2>Connect a bank</h2>
      <form @submit.prevent="connect">
        <label>Provider <input v-model="provider" required /></label>
        <label>Dummy username <input v-model="username" required /></label>
        <label>Dummy password <input v-model="password" type="password" required /></label>
        <p v-if="error" class="error">{{ error }}</p>
        <button>Connect and import</button>
      </form>
    </article>
    <article class="card">
      <h2>Score</h2>
      <p v-if="score">{{ score.score_band }}: {{ score.score }}/100</p>
      <p v-if="score">Average income: {{ score.monthly_income }} | Average outflow: {{ score.monthly_outflow }}</p>
      <p v-else>No score yet.</p>
    </article>
    <article class="card">
      <h2>Imported transactions</h2>
      <table>
        <thead><tr><th>Date</th><th>Description</th><th>Category</th><th>Amount</th></tr></thead>
        <tbody>
          <tr v-for="transaction in transactions" :key="transaction.id">
            <td>{{ transaction.date }}</td><td>{{ transaction.description }}</td>
            <td>{{ transaction.category }}</td><td>{{ transaction.amount }}</td>
          </tr>
        </tbody>
      </table>
    </article>
  </section>
</template>

