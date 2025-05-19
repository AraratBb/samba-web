<template>
  <v-row>
    <v-col cols="12">
      <v-card class="mb-4">
        <v-card-title class="d-flex align-center">
          <v-btn icon variant="text" class="mr-2" title="Вернуться назад" @click="navigateTo('/')">
            <v-icon>mdi-arrow-left</v-icon>
          </v-btn>
          <span>{{ serverConnection?.name || 'Сервер' }}</span>
          <v-chip class="ml-4" :color="isServiceRunning ? 'success' : 'error'" size="small">
            {{ isServiceRunning ? 'Работает' : 'Остановлен' }}
          </v-chip>
          <v-spacer />
          <v-btn color="info" class="mr-2" title="Показать конфигурацию Samba" @click="showConfigModal = true">
            <v-icon>mdi-file-document</v-icon>
          </v-btn>
          <v-btn color="primary" title="Обновить" @click="$emit('refresh')">
            <v-icon>mdi-refresh</v-icon>
          </v-btn>
        </v-card-title>
        <v-card-subtitle>{{ serverConnection?.host }}</v-card-subtitle>
      </v-card>
    </v-col>
  </v-row>

  <SambaConfigModal 
    v-model="showConfigModal" 
    :server-id="serverConnection?.id" 
  />
</template>

<script setup>
  import { ref } from 'vue'

  import SambaConfigModal from './SambaConfigModal.vue'

  const showConfigModal = ref(false)

  defineProps({
    serverConnection: {
      type: Object,
      default: () => ({})
    },
    isServiceRunning: {
      type: Boolean,
      default: false
    }
  })

  defineEmits(['refresh'])
</script>
