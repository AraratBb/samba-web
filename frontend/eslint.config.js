import js from '@eslint/js'
import importPlugin from 'eslint-plugin-import'
import vuePlugin from 'eslint-plugin-vue'
import vuetifyPlugin from 'eslint-plugin-vuetify'
import vueParser from 'vue-eslint-parser'

export default [
  // Base configurations
  js.configs.recommended,
  ...vuePlugin.configs['flat/recommended'],
  {
    ignores: ['node_modules/**', '.nuxt/**', '.output/**', 'dist/**', 'public/**']
  },
  {
    languageOptions: {
      parser: vueParser,
      parserOptions: {
        ecmaVersion: 'latest',
        sourceType: 'module'
      },
      globals: {
        // Browser globals
        fetch: 'readonly',
        window: 'readonly',
        document: 'readonly',
        navigator: 'readonly',
        console: 'readonly',
        process: 'readonly',
        module: 'readonly',
        require: 'readonly',
        __dirname: 'readonly',
        __filename: 'readonly',
        localStorage: 'readonly',
        sessionStorage: 'readonly',
        alert: 'readonly',
        confirm: 'readonly',
        prompt: 'readonly',
        FormData: 'readonly',
        File: 'readonly',
        Blob: 'readonly',
        URL: 'readonly',
        URLSearchParams: 'readonly',

        // Vue globals
        ref: 'readonly',
        reactive: 'readonly',
        computed: 'readonly',
        watch: 'readonly',
        onMounted: 'readonly',
        onUnmounted: 'readonly',
        onBeforeMount: 'readonly',
        onBeforeUnmount: 'readonly',

        // Nuxt globals
        defineNuxtConfig: 'readonly',
        definePageMeta: 'readonly',
        useNuxtApp: 'readonly',
        navigateTo: 'readonly',
        defineNuxtPlugin: 'readonly',
        useRoute: 'readonly',
        useRouter: 'readonly'
      }
    }
  },
  {
    files: ['**/*.{js,ts,vue}'],
    plugins: {
      vue: vuePlugin,
      import: importPlugin,
      vuetify: vuetifyPlugin
    },
    rules: {
      // Vue specific rules
      'vue/multi-word-component-names': 'off',
      'vue/no-v-html': 'off',
      'vue/require-default-prop': 'off',
      'vue/valid-v-slot': 'off',
      'vue/max-attributes-per-line': 'off',
      'vue/singleline-html-element-content-newline': 'off',
      'vue/html-self-closing': 'off',

      // JavaScript rules
      'no-unused-vars': 'warn',
      'no-undef': 'error',

      // Import sorting
      'import/order': [
        'warn',
        {
          groups: [
            'builtin',
            'external',
            'internal',
            'parent',
            'sibling',
            'index',
            'object',
            'type'
          ],
          'newlines-between': 'always',
          alphabetize: {
            order: 'asc',
            caseInsensitive: true
          }
        }
      ],

      // Vuetify attribute ordering
      'vuetify/no-deprecated-classes': 'error',
      'vuetify/grid-unknown-attributes': 'error'
    }
  }
]
