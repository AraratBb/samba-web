// plugins/vuetify.ts
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import * as directives from 'vuetify/directives'
import '@mdi/font/css/materialdesignicons.css'
import 'vuetify/styles'

export default defineNuxtPlugin(nuxtApp => {
  // Get theme from localStorage or use system preference if set to 'system'
  let savedTheme = 'light'
  let isSystemTheme = false

  if (process.client) {
    const storedTheme = localStorage.getItem('theme')

    if (storedTheme) {
      if (storedTheme === 'system') {
        // Check system preference
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
        savedTheme = prefersDark ? 'dark' : 'light'
        isSystemTheme = true
      } else {
        savedTheme = storedTheme
      }
    }

    // Add listener for system theme changes if using system theme
    if (isSystemTheme) {
      const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')

      const handleThemeChange = (e) => {
        if (localStorage.getItem('theme') === 'system') {
          nuxtApp.$vuetify.theme.global.name.value = e.matches ? 'dark' : 'light'
        }
      }

      mediaQuery.addEventListener('change', handleThemeChange)
    }
  }

  const vuetify = createVuetify({
    components,
    directives,
    theme: {
      defaultTheme: savedTheme,
      themes: {
        light: {
          colors: {
            primary: '#1867C0',
            secondary: '#5CBBF6',
            accent: '#4CAF50',
            error: '#FF5252',
            info: '#2196F3',
            success: '#4CAF50',
            warning: '#FFC107'
          }
        },
        dark: {
          colors: {
            primary: '#2196F3',
            secondary: '#424242',
            accent: '#FF4081',
            error: '#FF5252',
            info: '#2196F3',
            success: '#4CAF50',
            warning: '#FB8C00'
          }
        }
      }
    }
  })

  nuxtApp.vueApp.use(vuetify)
})
