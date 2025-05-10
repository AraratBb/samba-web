<template>
  <v-app>
    <v-app-bar app color="primary" dark>
      <v-app-bar-title>Samba Web</v-app-bar-title>
      <v-spacer></v-spacer>
      <v-chip v-if="isLoggedIn && user" class="mr-3">
        <v-avatar left>
          <v-icon>mdi-account</v-icon>
        </v-avatar>
        {{ user.username }}
      </v-chip>
      <v-btn icon @click="logout" v-if="isLoggedIn">
        <v-icon>mdi-logout</v-icon>
      </v-btn>
      <v-btn v-else to="/login" text>
        Login
      </v-btn>
    </v-app-bar>

    <v-navigation-drawer app>
      <v-list>
        <v-list-item to="/" exact>
          <template v-slot:prepend>
            <v-icon>mdi-home</v-icon>
          </template>
          <v-list-item-title>Home</v-list-item-title>
        </v-list-item>

        <v-list-item to="/shares">
          <template v-slot:prepend>
            <v-icon>mdi-folder-network</v-icon>
          </template>
          <v-list-item-title>Shares</v-list-item-title>
        </v-list-item>

        <v-list-item to="/users">
          <template v-slot:prepend>
            <v-icon>mdi-account-group</v-icon>
          </template>
          <v-list-item-title>Users</v-list-item-title>
        </v-list-item>

        <v-list-item to="/settings">
          <template v-slot:prepend>
            <v-icon>mdi-cog</v-icon>
          </template>
          <v-list-item-title>Settings</v-list-item-title>
        </v-list-item>
      </v-list>
    </v-navigation-drawer>

    <v-main>
      <v-container fluid>
        <slot />
      </v-container>
    </v-main>

    <v-footer app color="primary" dark>
      <span>&copy; {{ new Date().getFullYear() }} Samba Web</span>
    </v-footer>
  </v-app>
</template>

<script setup>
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
