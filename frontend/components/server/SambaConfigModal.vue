<template>
  <v-dialog v-model="dialog" max-width="800">
    <v-card>
      <v-card-title class="text-h5">
        Конфигурация Samba
      </v-card-title>
      <v-card-text>
        <v-alert v-if="error" type="error" class="mb-4">
          {{ error }}
        </v-alert>
        <v-skeleton-loader v-if="loading" type="article" />
        <v-textarea
          v-else
          v-model="config"
          readonly
          variant="outlined"
          rows="20"
          class="config-content"
          :prepend-icon="'mdi-content-copy'"
          @click:prepend="copyToClipboard"
        ></v-textarea>
      </v-card-text>
      <v-card-actions>
        <v-spacer></v-spacer>
        <v-btn color="primary" text @click="dialog = false">Закрыть</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup>
import { ref, watch } from 'vue'

import api from '~/services/api'

const props = defineProps({
  serverId: {
    type: [Number, String],
    required: true
  },
  modelValue: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue'])

const config = ref('')
const loading = ref(false)
const error = ref(null)
const dialog = ref(false)

// Sync dialog with v-model
watch(() => props.modelValue, (val) => {
  dialog.value = val
})

watch(() => dialog.value, (val) => {
  emit('update:modelValue', val)
  if (val) {
    fetchConfig()
  }
})

async function fetchConfig() {
  loading.value = true
  error.value = null

  try {
    const data = await api.sambaService.getSambaConfig(props.serverId)
    config.value = data.config
  } catch (err) {
    error.value = err.message || 'Не удалось получить конфигурацию Samba'
    console.error('Error fetching Samba configuration:', err)
  } finally {
    loading.value = false
  }
}

function copyToClipboard() {
  if (!config.value) return

  navigator.clipboard.writeText(config.value)
    .then(() => {
      // You could add a notification here if desired
      console.log('Configuration copied to clipboard')
    })
    .catch(err => {
      console.error('Failed to copy configuration:', err)
    })
}
</script>

<style scoped>
.config-content {
  font-family: monospace;
}

</style>
