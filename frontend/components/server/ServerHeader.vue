<template>
  <v-row>
    <v-col cols="12">
      <v-card class="mb-4">
        <v-card-title class="d-flex align-center">
          <v-btn icon variant="text" class="mr-2" @click="navigateTo('/')">
            <v-icon>mdi-arrow-left</v-icon>
          </v-btn>
          <span>{{ serverConnection?.name || 'Server' }}</span>
          <v-chip class="ml-4" :color="isServiceRunning ? 'success' : 'error'" size="small">
            {{ isServiceRunning ? 'Running' : 'Stopped' }}
          </v-chip>
          <v-spacer />
          <v-btn color="primary" @click="$emit('refresh')">
            <v-icon>mdi-refresh</v-icon>
          </v-btn>
        </v-card-title>
        <v-card-subtitle>{{ serverConnection?.host }}</v-card-subtitle>
      </v-card>
    </v-col>
  </v-row>
</template>

<script setup>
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
