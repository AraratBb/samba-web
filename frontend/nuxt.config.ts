// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2024-11-01',
  devtools: { enabled: true },

  // Add Vuetify plugin
  plugins: ['~/plugins/vuetify.ts'],

  // CSS configuration
  css: ['vuetify/styles', '@mdi/font/css/materialdesignicons.css'],

  // Build configuration
  build: {
    transpile: ['vuetify'],
  },

  // Vite configuration
  vite: {
    define: {
      'process.env.DEBUG': false,
    },
    ssr: {
      noExternal: ['vuetify'],
    },
  }
})
