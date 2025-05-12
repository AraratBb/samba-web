// API plugin for Nuxt

import api from '~/services/api'

export default defineNuxtPlugin(
  // eslint-disable-next-line no-unused-vars
  nuxtApp => {
  return {
    provide: {
      api
    }
  }
})
