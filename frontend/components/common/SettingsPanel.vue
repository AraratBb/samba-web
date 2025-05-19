<template>
  <v-navigation-drawer
    v-model="isOpen"
    location="right"
    temporary
    width="300"
  >
    <v-list>
      <v-list-item>
        <template #prepend>
          <v-icon>mdi-cog</v-icon>
        </template>
        <v-list-item-title class="text-h6">Настройки</v-list-item-title>
      </v-list-item>

      <v-divider class="my-2"></v-divider>

      <v-list-item>
        <v-list-item-title>Тема</v-list-item-title>
        <v-list-item-subtitle>Выберите тему оформления</v-list-item-subtitle>

        <v-radio-group
          v-model="selectedTheme"
          class="mt-2 theme-group"
          column
          density="comfortable"
          @update:model-value="changeTheme"
        >
          <!-- Light -->
          <v-radio
            value="light"
            color="primary"
            class="theme-radio"
          >
            <template #label>
              <div class="d-flex align-center gap-2">
                <v-icon icon="mdi-weather-sunny" />
                <span>Светлая</span>
              </div>
            </template>
          </v-radio>

          <!-- Dark -->
          <v-radio
            value="dark"
            color="primary"
            class="theme-radio"
          >
            <template #label>
              <div class="d-flex align-center gap-2">
                <v-icon icon="mdi-weather-night" />
                <span>Темная</span>
              </div>
            </template>
          </v-radio>

          <!-- System -->
          <v-radio
            value="system"
            color="primary"
            class="theme-radio"
          >
            <template #label>
              <div class="d-flex align-center gap-2">
                <v-icon icon="mdi-monitor" />
                <span>Системная</span>
              </div>
            </template>
          </v-radio>
        </v-radio-group>
      </v-list-item>
    </v-list>
  </v-navigation-drawer>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { useTheme } from 'vuetify'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue'])

const isOpen = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value)
})

// Get Vuetify theme instance
const theme = useTheme()
const selectedTheme = ref('system')
const mediaQuery = ref(null)
const handleThemeChange = ref(null)

// Load theme from localStorage on component mount
onMounted(() => {
  // Set up media query for system theme detection
  mediaQuery.value = window.matchMedia('(prefers-color-scheme: dark)')

  // Create handler function for theme changes
  handleThemeChange.value = () => {
    if (selectedTheme.value === 'system') {
      applyTheme('system')
    }
  }

  // Add listener for system theme changes
  mediaQuery.value.addEventListener('change', handleThemeChange.value)

  // Load saved theme
  const savedTheme = localStorage.getItem('theme')
  if (savedTheme) {
    selectedTheme.value = savedTheme
  }

  // Apply theme
  applyTheme(selectedTheme.value)
})

// Apply theme when changed
const changeTheme = (themeValue) => {
  localStorage.setItem('theme', themeValue)
  applyTheme(themeValue)
}

// Apply the selected theme to the application
const applyTheme = (themeValue) => {
  if (themeValue === 'system') {
    // Check system preference
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
    theme.global.name.value = prefersDark ? 'dark' : 'light'
  } else {
    theme.global.name.value = themeValue
  }
}

// Watch for theme changes and apply them
watch(selectedTheme, (newTheme) => {
  // Apply the new theme
  applyTheme(newTheme)
})

// Clean up event listeners when component is unmounted
onBeforeUnmount(() => {
  if (mediaQuery.value && handleThemeChange.value) {
    mediaQuery.value.removeEventListener('change', handleThemeChange.value)
  }
})
</script>
