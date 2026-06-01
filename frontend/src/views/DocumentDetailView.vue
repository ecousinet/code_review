<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

import { fetchDocumentDetail } from '../api'

const route = useRoute()
const document = ref(null)
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    document.value = await fetchDocumentDetail(route.params.id)
  } catch (requestError) {
    error.value = requestError.response?.status === 404 ? 'Document not found.' : 'Unable to load document.'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <section>
    <p><RouterLink to="/kyc">Back to identity verification</RouterLink></p>
    <h1>Document details</h1>
    <p v-if="loading">Loading document...</p>
    <p v-else-if="error" class="error">{{ error }}</p>
    <template v-else>
      <article class="card">
        <h2>{{ document.doc_type }}</h2>
        <dl>
          <dt>OCR status</dt><dd>{{ document.ocr_status }}</dd>
          <dt>Name</dt><dd>{{ document.full_name }}</dd>
          <dt>Date of birth</dt><dd>{{ document.date_of_birth }}</dd>
          <dt>Document number</dt><dd>{{ document.document_number }}</dd>
          <dt>Expiry date</dt><dd>{{ document.expiry_date }}</dd>
          <dt>Uploaded at</dt><dd>{{ document.uploaded_at }}</dd>
        </dl>
      </article>
      <article class="card">
        <h2>Application</h2>
        <p>Status: <strong>{{ document.application.status }}</strong></p>
        <p v-if="document.application.rejection_reason" class="error">
          {{ document.application.rejection_reason }}
        </p>
      </article>
      <article class="card">
        <h2>Verification timeline</h2>
        <ol class="timeline">
          <li v-for="entry in document.timeline" :key="entry.event">
            <strong>{{ entry.event }}</strong>
            <span>{{ entry.status }}</span>
            <time>{{ entry.occurred_at }}</time>
          </li>
        </ol>
      </article>
    </template>
  </section>
</template>
