<template>
  <v-app>
    <v-app-bar app color="primary" dark>
      <v-app-bar-title>
        <nuxt-link
          to="/"
          style="text-decoration: none; color: inherit; display: flex; align-items: center"
        >
          <v-icon class="mr-2"> mdi-server </v-icon>
          Управление Samba
        </nuxt-link>
      </v-app-bar-title>
      <v-spacer />
      <v-chip v-if="isLoggedIn && user" class="mr-3">
        <v-avatar left>
          <v-icon>mdi-account</v-icon>
        </v-avatar>
        {{ user.username }}
      </v-chip>
      <v-btn v-if="isLoggedIn" icon class="mr-2" title="Настройки" @click="showSettings = true">
        <v-icon>mdi-cog</v-icon>
      </v-btn>
      <v-btn v-if="isLoggedIn" icon title="Выйти" @click="logout">
        <v-icon>mdi-logout</v-icon>
      </v-btn>
      <v-btn v-else to="/login" text> Войти </v-btn>
    </v-app-bar>

    <v-main>
      <v-container fluid>
        <slot />
      </v-container>
    </v-main>

    <!-- Settings Panel -->
    <SettingsPanel v-model="showSettings" />
  </v-app>
</template>

<script setup>
  import { ref, computed, onMounted } from 'vue'

  import SettingsPanel from '~/components/common/SettingsPanel.vue'

  const { $auth } = useNuxtApp()

  // Settings panel state
  const showSettings = ref(false)

  // Check if user is logged in
  const isLoggedIn = computed(() => $auth.state.isLoggedIn)
  const user = computed(() => $auth.state.user)

  // Redirect to login if not logged in
  onMounted(() => {
    if (!isLoggedIn.value) {
      navigateTo('/login')
    }
  })

  const logout = async () => {
    try {
      // Call the logout method from the auth plugin
      await $auth.logout()
      // Navigate to the login page
      navigateTo('/login')
    } catch (error) {
      console.error('Logout error:', error)
    }
  }
</script>
