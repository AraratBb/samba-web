<template>
  <v-container>
    <v-row justify="center">
      <v-col cols="12" md="8">
        <v-card class="mt-5">
          <v-card-title class="text-h4">
            Welcome to Samba Web
            <client-only>
              <span v-if="user">, {{ user.username }}</span>
            </client-only>
          </v-card-title>
          <v-card-text>
            <p class="text-body-1">
              You are now logged in to the Samba Web application. This is a simple dashboard that will be expanded in the future.
            </p>
            <v-divider class="my-4"></v-divider>
            <p class="text-body-1">
              From here, you can manage your Samba shares and configurations.
            </p>
          </v-card-text>
          <v-card-actions>
            <v-spacer></v-spacer>
            <v-btn color="error" @click="logout">
              Logout
            </v-btn>
          </v-card-actions>
        </v-card>
      </v-col>
    </v-row>
  </v-container>
</template>

<script setup>
import { useNuxtApp } from '#app';

definePageMeta({
  layout: 'default'
});

const { $auth } = useNuxtApp();

// Check if user is logged in
const isLoggedIn = computed(() => $auth.state.isLoggedIn);
const user = computed(() => $auth.state.user);

// Redirect to login if not logged in
onMounted(() => {
  if (!isLoggedIn.value) {
    navigateTo('/login');
  }
});

const logout = async () => {
  try {
    // Call the logout method from the auth plugin
    await $auth.logout();
    // Navigate to the login page
    navigateTo('/login');
  } catch (error) {
    console.error('Logout error:', error);
  }
}
</script>
