<script setup>
import { ref } from 'vue'

defineProps({
  count: { type: Number, default: 0 },
  loading: { type: Boolean, default: false },
})

const emit = defineEmits(['search', 'reset'])
const term = ref('')

function submit() {
  const query = term.value.trim()
  if (query) emit('search', query)
}

function reset() {
  term.value = ''
  emit('reset')
}
</script>

<template>
  <article class="card">
    <h2>Search documents</h2>
    <form class="search-form" @submit.prevent="submit">
      <label>
        Name or document number
        <input v-model="term" maxlength="100" placeholder="Search your documents" />
      </label>
      <div class="actions">
        <button :disabled="loading">Search</button>
        <button type="button" :disabled="loading" @click="reset">Clear</button>
      </div>
    </form>
    <p>{{ count }} matching document{{ count === 1 ? '' : 's' }}</p>
  </article>
</template>
