<template>
  <v-container class="fill-height" fluid>
    <v-row align="center" justify="center">
      <v-col cols="12" sm="8" md="6" lg="4">
        <v-card class="elevation-12">
          <v-toolbar color="primary" dark flat>
            <v-toolbar-title>Register</v-toolbar-title>
            <v-spacer></v-spacer>
          </v-toolbar>
          <v-card-text>
            <v-form ref="form" v-model="valid" lazy-validation>
              <v-text-field
                v-model="username"
                label="Username"
                prepend-icon="mdi-account"
                :rules="usernameRules"
                required
              ></v-text-field>

              <v-text-field
                v-model="email"
                label="Email"
                prepend-icon="mdi-email"
                :rules="emailRules"
                required
              ></v-text-field>

              <v-text-field
                v-model="password"
                label="Password"
                prepend-icon="mdi-lock"
                :rules="passwordRules"
                :type="showPassword ? 'text' : 'password'"
                required
                :append-icon="showPassword ? 'mdi-eye' : 'mdi-eye-off'"
                @click:append="showPassword = !showPassword"
              ></v-text-field>

              <v-text-field
                v-model="confirmPassword"
                label="Confirm Password"
                prepend-icon="mdi-lock-check"
                :rules="confirmPasswordRules"
                :type="showPassword ? 'text' : 'password'"
                required
              ></v-text-field>
            </v-form>
          </v-card-text>
          <v-alert
            v-if="error"
            type="error"
            class="mt-3"
            dismissible
          >
            {{ error }}
          </v-alert>
          <v-card-actions>
            <v-spacer></v-spacer>
            <v-btn 
              color="primary" 
              @click="register" 
              :disabled="!valid || loading"
              :loading="loading"
            >
              Register
            </v-btn>
          </v-card-actions>
          <v-card-text class="text-center">
            Already have an account?
            <NuxtLink to="/login" class="text-decoration-none">
              Login
            </NuxtLink>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>
  </v-container>
</template>

<script setup>
definePageMeta({
  layout: 'auth'
});

const { $auth } = useNuxtApp();
const valid = ref(false)
const username = ref('')
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const showPassword = ref(false)
const error = ref('')

// Use the reactive state from the auth plugin
const loading = computed(() => $auth.state.loading);
const authError = computed(() => $auth.state.error);

// Update local error when auth error changes
watch(authError, (newError) => {
  if (newError) {
    error.value = typeof newError === 'string' ? newError : 'Failed to register. Please try again.';
  }
});

const usernameRules = [
  v => !!v || 'Username is required',
  v => v.length >= 3 || 'Username must be at least 3 characters',
]

const emailRules = [
  v => !!v || 'Email is required',
  v => /.+@.+\..+/.test(v) || 'Email must be valid',
]

const passwordRules = [
  v => !!v || 'Password is required',
  v => v.length >= 6 || 'Password must be at least 6 characters',
]

const confirmPasswordRules = [
  v => !!v || 'Confirm password is required',
  v => v === password.value || 'Passwords must match',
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
