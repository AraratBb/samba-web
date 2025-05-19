<template>
  <v-container class="fill-height" fluid>
    <v-row align="center" justify="center">
      <v-col cols="12" sm="8" md="6" lg="4">
        <v-card class="elevation-12">
          <v-toolbar color="primary" dark flat>
            <v-toolbar-title>Вход</v-toolbar-title>
            <v-spacer />
          </v-toolbar>
          <v-card-text>
            <v-form ref="form" v-model="valid" lazy-validation>
              <v-text-field
                v-model="username"
                label="Имя пользователя"
                prepend-icon="mdi-account"
                :rules="usernameRules"
                required
              />

              <v-text-field
                v-model="password"
                label="Пароль"
                prepend-icon="mdi-lock"
                :rules="passwordRules"
                :type="showPassword ? 'text' : 'password'"
                required
                :append-icon="showPassword ? 'mdi-eye' : 'mdi-eye-off'"
                @click:append="showPassword = !showPassword"
              />
            </v-form>
          </v-card-text>
          <v-alert v-if="error" type="error" class="mt-3" dismissible>
            {{ error }}
          </v-alert>
          <v-card-actions>
            <v-spacer />
            <v-btn color="primary" :disabled="!valid || loading" :loading="loading" @click="login">
              Войти
            </v-btn>
          </v-card-actions>
          <v-card-text class="text-center">
            Нет учетной записи?
            <NuxtLink to="/register" class="text-decoration-none"> Зарегистрироваться </NuxtLink>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>
  </v-container>
</template>

<script setup>
  definePageMeta({
    layout: 'auth'
  })

  const { $auth } = useNuxtApp()
  const valid = ref(false)
  const username = ref('')
  const password = ref('')
  const showPassword = ref(false)
  const error = ref('')

  // Use the reactive state from the auth plugin
  const loading = computed(() => $auth.state.loading)
  const authError = computed(() => $auth.state.error)

  // Update local error when auth error changes
  watch(authError, newError => {
    if (newError) {
      error.value =
        typeof newError === 'string' ? newError : 'Не удалось войти. Пожалуйста, проверьте ваши учетные данные.'
    }
  })

  const usernameRules = [
    v => !!v || 'Имя пользователя обязательно',
    v => v.length >= 3 || 'Имя пользователя должно содержать не менее 3 символов'
  ]

  const passwordRules = [
    v => !!v || 'Пароль обязателен',
    v => v.length >= 4 || 'Пароль должен содержать не менее 6 символов'
  ]

  const login = async () => {
    error.value = ''

    try {
      // Call the login method from the auth plugin
      await $auth.login(username.value, password.value)
      // Navigate to the home page on success
      navigateTo('/')
    } catch (err) {
      // Error is handled by the watcher
      console.error('Login error:', err)
    }
  }
</script>
