<template>
  <v-card>
    <v-card-title class="d-flex align-center">
      <span>Журналы сервисов Samba</span>
      <v-spacer />
      <v-select
        v-model="logService"
        :items="['smbd', 'nmbd']"
        label="Сервис"
        density="compact"
        class="ml-2"
        style="max-width: 150px"
        @update:model-value="updateLogService"
      />
      <v-select
        v-model="logLines"
        :items="[50, 100, 200, 500]"
        label="Строки"
        density="compact"
        class="ml-2"
        style="max-width: 150px"
        @update:model-value="updateLogLines"
      />
    </v-card-title>
    <v-card-text>
      <v-sheet
        class="bg-grey-lighten-4 pa-4"
        rounded
        style="font-family: monospace; white-space: pre-wrap; overflow-x: auto"
      >
        {{ logs?.join('\n') || 'Логи недоступны' }}
      </v-sheet>
    </v-card-text>
  </v-card>
</template>

<script setup>
  import { defineProps, defineEmits, computed, onMounted } from 'vue'

  import { useNuxtApp } from '#app'
  import { useLogs } from '~/composables/useLogs'

  const props = defineProps({
    serverId: {
      type: String,
      required: true
    }
  })

  const emit = defineEmits(['update:logs'])

  // Get API from Nuxt app
  const { $api } = useNuxtApp()

  // Get logs methods from composable
  const {
    logs,
    logService,
    logLines,
    fetchLogs,
    updateLogService: updateService,
    updateLogLines: updateLines
  } = useLogs(
    $api,
    computed(() => props.serverId)
  )

  // Update log service
  const updateLogService = service => {
    updateService(service)
    emit('update:logs', logs.value)
  }

  // Update log lines
  const updateLogLines = lines => {
    updateLines(lines)
    emit('update:logs', logs.value)
  }

  // Fetch logs on mount
  onMounted(() => {
    fetchLogs()
  })
</script>
