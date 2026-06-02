<script setup>
defineProps({
  documents: {
    type: Array,
    required: true,
  },
})

function formattedFilename(document) {
  return document.original_filename || 'Unnamed document'
}
</script>

<template>
  <article class="card document-details">
    <h2>Document details</h2>
    <p v-if="documents.length === 0">No identity document uploaded yet.</p>
    <section v-for="document in documents" :key="document.id" class="document-summary">
      <dl>
        <dt>File</dt><dd class="document-label" v-html="formattedFilename(document)"></dd>
        <dt>Extracted name</dt><dd>{{ document.full_name || 'Not available' }}</dd>
        <dt>OCR status</dt><dd>{{ document.ocr_status }}</dd>
        <dt>KYC status</dt><dd>{{ document.application_status }}</dd>
        <template v-if="document.rejection_reason">
          <dt>Rejection reason</dt><dd class="error">{{ document.rejection_reason }}</dd>
        </template>
      </dl>
    </section>
  </article>
</template>
