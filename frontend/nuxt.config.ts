// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  // Disable SSR to make the app a SPA (resolves hydration mismatch errors)
  ssr: false,

  compatibilityDate: '2024-11-01',
  devtools: { enabled: true },

  // Add modules
  modules: ['@nuxtjs/eslint-module'],

  // ESLint configuration
  eslint: {
    lintOnStart: true,
    include: ['**/*.{js,ts,vue}']
  },

  // Add plugins
  plugins: ['~/plugins/vuetify.ts', '~/plugins/auth.js', '~/plugins/api.js'],

  // CSS configuration
  css: ['vuetify/styles', '@mdi/font/css/materialdesignicons.css'],

  // Build configuration
  build: {
    transpile: ['vuetify']
  },

  // Vite configuration
  vite: {
    define: {
      'process.env.DEBUG': false
    },
    ssr: {
      noExternal: ['vuetify']
    }
  }
})
