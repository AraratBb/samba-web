<template>
  <v-container class="fill-height" fluid>
    <v-row align="center" justify="center">
      <v-col cols="12" sm="8" md="6" lg="4">
        <v-card class="elevation-12">
          <v-toolbar color="primary" dark flat>
            <v-toolbar-title>Регистрация</v-toolbar-title>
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
                v-model="email"
                label="Электронная почта"
                prepend-icon="mdi-email"
                :rules="emailRules"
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

              <v-text-field
                v-model="confirmPassword"
                label="Подтвердите пароль"
                prepend-icon="mdi-lock-check"
                :rules="confirmPasswordRules"
                :type="showPassword ? 'text' : 'password'"
                required
              />
            </v-form>
          </v-card-text>
          <v-alert v-if="error" type="error" class="mt-3" dismissible>
            {{ error }}
          </v-alert>
          <v-card-actions>
            <v-spacer />
            <v-btn
              color="primary"
              :disabled="!valid || loading"
              :loading="loading"
              @click="register"
            >
              Зарегистрироваться
            </v-btn>
          </v-card-actions>
          <v-card-text class="text-center">
            Уже есть учетная запись?
            <NuxtLink to="/login" class="text-decoration-none"> Войти </NuxtLink>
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
  const email = ref('')
  const password = ref('')
  const confirmPassword = ref('')
  const showPassword = ref(false)
  const error = ref('')

  // Use the reactive state from the auth plugin
  const loading = computed(() => $auth.state.loading)
  const authError = computed(() => $auth.state.error)

  // Update local error when auth error changes
  watch(authError, newError => {
    if (newError) {
      error.value =
        typeof newError === 'string' ? newError : 'Не удалось зарегистрироваться. Пожалуйста, попробуйте снова.'
    }
  })

  const usernameRules = [
    v => !!v || 'Имя пользователя обязательно',
    v => v.length >= 3 || 'Имя пользователя должно содержать не менее 3 символов'
  ]

  const emailRules = [
    v => !!v || 'Электронная почта обязательна',
    v => /.+@.+\..+/.test(v) || 'Электронная почта должна быть действительной'
  ]

  const passwordRules = [
    v => !!v || 'Пароль обязателен',
    v => v.length >= 6 || 'Пароль должен содержать не менее 6 символов'
  ]

  const confirmPasswordRules = [
    v => !!v || 'Подтверждение пароля обязательно',
    v => v === password.value || 'Пароли должны совпадать'
  ]

  const register = async () => {
    error.value = ''

    try {
      // Call the register method from the auth plugin
      await $auth.register({
        username: username.value,
        email: email.value,
        password: password.value
      })

      // Navigate to the login page on success
      navigateTo('/login')
    } catch (err) {
      // Error is handled by the watcher
      console.error('Registration error:', err)
    }
  }
</script>
