<template>
  <v-app>
    <v-app-bar app color="primary" dark flat>
      <v-app-bar-title>Samba Web</v-app-bar-title>
    </v-app-bar>

    <v-main>
      <slot />
    </v-main>

    <v-footer app color="primary" dark>
      <span>&copy; {{ new Date().getFullYear() }} Samba Web</span>
    </v-footer>
  </v-app>
</template>
