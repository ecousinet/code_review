import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import DocumentDetailsPanel from './DocumentDetailsPanel.vue'

describe('DocumentDetailsPanel', () => {
  it('renders extracted details for an uploaded document', () => {
    const wrapper = mount(DocumentDetailsPanel, {
      props: {
        documents: [
          {
            id: 7,
            original_filename: 'passport-renewal.pdf',
            full_name: 'Demo Customer',
            ocr_status: 'DONE',
            application_status: 'VERIFIED',
            rejection_reason: '',
          },
        ],
      },
    })

    expect(wrapper.text()).toContain('passport-renewal.pdf')
    expect(wrapper.text()).toContain('Demo Customer')
    expect(wrapper.text()).toContain('DONE')
    expect(wrapper.text()).toContain('VERIFIED')
  })
})
