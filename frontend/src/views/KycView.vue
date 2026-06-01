<script setup>
import { onMounted, ref } from 'vue'

import api, { searchDocuments } from '../api'
import DocumentSearchBar from '../components/DocumentSearchBar.vue'

const docType = ref('PASSPORT')
const file = ref(null)
const documents = ref([])
const application = ref(null)
const error = ref('')
const searchResults = ref([])
const searchCount = ref(0)
const searchPage = ref(1)
const searchPageSize = 5
const searchTerm = ref('')
const searchLoading = ref(false)

async function load() {
  documents.value = (await api.get('/kyc/documents')).data
  application.value = (await api.get('/kyc/application')).data
}

async function submit() {
  error.value = ''
  const body = new FormData()
  body.append('doc_type', docType.value)
  body.append('file', file.value)
  try {
    await api.post('/kyc/documents', body)
    await load()
  } catch (requestError) {
    error.value = requestError.response?.data?.file?.join(' ') || 'Upload failed.'
  }
}

async function download(document) {
  const response = await api.get(`/kyc/documents/${document.id}/file`, { responseType: 'blob' })
  const href = URL.createObjectURL(response.data)
  const anchor = window.document.createElement('a')
  anchor.href = href
  anchor.download = `identity-document-${document.id}`
  anchor.click()
  URL.revokeObjectURL(href)
}

async function runSearch(term, page = 1) {
  searchLoading.value = true
  try {
    const response = await searchDocuments({ query: term, page, pageSize: searchPageSize })
    searchTerm.value = term
    searchPage.value = response.page
    searchCount.value = response.count
    searchResults.value = response.results
  } finally {
    searchLoading.value = false
  }
}

function clearSearch() {
  searchTerm.value = ''
  searchPage.value = 1
  searchCount.value = 0
  searchResults.value = []
}

onMounted(load)
</script>

<template>
  <section>
    <h1>Identity verification</h1>
    <article class="card">
      <p>Status: <strong>{{ application?.status }}</strong></p>
      <p v-if="application?.rejection_reason" class="error">{{ application.rejection_reason }}</p>
      <form @submit.prevent="submit">
        <label>
          Document type
          <select v-model="docType">
            <option value="PASSPORT">Passport</option>
            <option value="ID_CARD">ID card</option>
            <option value="DRIVER_LICENSE">Driver license</option>
          </select>
        </label>
        <label>Document file <input type="file" accept=".jpg,.jpeg,.png,.pdf" required @change="file = $event.target.files[0]" /></label>
        <p v-if="error" class="error">{{ error }}</p>
        <button>Upload and verify</button>
      </form>
    </article>
    <DocumentSearchBar
      :count="searchCount"
      :loading="searchLoading"
      @search="runSearch"
      @reset="clearSearch"
    />
    <article v-if="searchTerm" class="card">
      <h2>Search results</h2>
      <p v-if="!searchResults.length">No matching documents.</p>
      <ul v-else>
        <li v-for="document in searchResults" :key="document.id">
          {{ document.doc_type }}: {{ document.full_name }} ({{ document.document_number }})
          <button @click="download(document)">Download</button>
        </li>
      </ul>
      <div class="actions">
        <button :disabled="searchPage === 1 || searchLoading" @click="runSearch(searchTerm, searchPage - 1)">
          Previous
        </button>
        <span>Page {{ searchPage }}</span>
        <button
          :disabled="searchPage * searchPageSize >= searchCount || searchLoading"
          @click="runSearch(searchTerm, searchPage + 1)"
        >
          Next
        </button>
      </div>
    </article>
    <article v-for="document in documents" :key="document.id" class="card">
      <h2>{{ document.doc_type }}</h2>
      <dl>
        <dt>OCR status</dt><dd>{{ document.ocr_status }}</dd>
        <dt>Name</dt><dd>{{ document.full_name }}</dd>
        <dt>Date of birth</dt><dd>{{ document.date_of_birth }}</dd>
        <dt>Document number</dt><dd>{{ document.document_number }}</dd>
        <dt>Expiry date</dt><dd>{{ document.expiry_date }}</dd>
      </dl>
      <button @click="download(document)">Download stored file</button>
    </article>
  </section>
</template>
