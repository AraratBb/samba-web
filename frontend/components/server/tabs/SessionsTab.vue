<template>
  <v-card>
    <v-card-title>Connected Sessions</v-card-title>
    <v-card-text>
      <v-table>
        <thead>
          <tr>
            <th>User</th>
            <th>Client</th>
            <th>Connected Since</th>
            <th>Protocol</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(session, index) in connectedSessions" :key="index">
            <td>{{ session.username }}</td>
            <td>{{ session.client }}</td>
            <td>{{ session.connected_since }}</td>
            <td>{{ session.protocol }}</td>
          </tr>
          <tr v-if="!connectedSessions || connectedSessions.length === 0">
            <td colspan="4" class="text-center">No active sessions</td>
          </tr>
        </tbody>
      </v-table>
    </v-card-text>
  </v-card>
</template>

<script setup>
import { defineProps } from 'vue';

defineProps({
  connectedSessions: {
    type: Array,
    default: () => []
  }
});
</script>

<style scoped>
/* :deep() needed for v-table shadow-DOM-like structure */
:deep(.v-table tbody tr:nth-child(odd)) {
  background: rgba(var(--v-theme-on-surface), .04);
}
</style>