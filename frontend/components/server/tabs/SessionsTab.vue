<template>
  <v-card>
    <v-card-title>Подключенные сессии</v-card-title>
    <v-card-text>
      <!-- Display error message if present -->
      <v-alert v-if="hasError" type="error" class="mb-4">
        {{ errorMessage }}
      </v-alert>

      <!-- Display sessions table if no error -->
      <v-table v-else>
        <thead>
          <tr>
            <th>PID</th>
            <th>Пользователь</th>
            <th>Группа</th>
<!--            <th>Сервер</th>-->
            <th>Протокол</th>
            <!--        <th>Шифрование</th>
            <th>Подпись</th>-->
            <th>Ресурсы</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(session, index) in connectedSessions" :key="index">
            <td>{{ session.pid }}</td>
            <td>{{ session.username }}</td>
            <td>{{ session.group || session.groupname }}</td>
<!--            <td>{{ session.machine }}</td>-->
            <td>{{ session.protocol_version }}</td>
            <!--            <td>{{ session.encryption }}</td>
            <td>{{ session.signing }}</td>-->
            <td>
              <div v-if="session.shares && session.shares.length > 0">
                <div v-for="(share, shareIndex) in session.shares" :key="shareIndex" class="mb-2">
                  <strong>{{ share.name }}</strong> ({{ share.permissions }})
                  <div v-if="share.connected_at" class="text-caption">
                    Подключено: {{ formatDateTime(share.connected_at) }}
                  </div>
                  <!--                  <div v-if="share.encryption || share.signing" class="text-caption">
                    <span v-if="share.encryption">Шифрование: {{ share.encryption }}</span>
                    <span v-if="share.encryption && share.signing"> | </span>
                    <span v-if="share.signing">Подпись: {{ share.signing }}</span>
                  </div>-->
                </div>
              </div>
              <div v-else>Нет ресурсов</div>
            </td>
          </tr>
          <tr v-if="!connectedSessions || connectedSessions.length === 0">
            <td colspan="8" class="text-center">Нет активных сессий</td>
          </tr>
        </tbody>
      </v-table>
    </v-card-text>
  </v-card>
</template>

<script setup>
  import { defineProps, computed } from 'vue'

  const props = defineProps({
    connectedSessions: {
      type: Array,
      default: () => []
    }
  })

  // Function to format ISO 8601 datetime strings
  const formatDateTime = isoString => {
    try {
      const date = new Date(isoString)
      if (isNaN(date.getTime())) {
        return isoString // Return original string if parsing fails
      }
      return date.toLocaleString()
    } catch (error) {
      console.error('Error formatting date:', error)
      return isoString
    }
  }

  // Check if the sessions data contains an error
  const hasError = computed(() => {
    return props.connectedSessions.length > 0 && props.connectedSessions[0].error !== undefined
  })

  // Extract the error message from the sessions data
  const errorMessage = computed(() => {
    if (hasError.value) {
      return props.connectedSessions[0].message || props.connectedSessions[0].error
    }
    return ''
  })
</script>

<style scoped>
  /* :deep() needed for v-table shadow-DOM-like structure */
  :deep(.v-table tbody tr:nth-child(odd)) {
    background: rgba(var(--v-theme-on-surface), 0.04);
  }
</style>
