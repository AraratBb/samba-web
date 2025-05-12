<template>
  <v-row>
    <v-col cols="12" md="6">
      <v-card>
        <v-card-title>Service Status</v-card-title>
        <v-card-text>
          <v-list>
            <v-list-item v-for="(value, key) in servicesList" :key="key">
              <template v-slot:prepend>
                <v-icon :color="value.active ? 'success' : 'error'">
                  {{ value.active ? 'mdi-check-circle' : 'mdi-alert-circle' }}
                </v-icon>
              </template>
              <v-list-item-title>{{ key }}</v-list-item-title>
              <v-list-item-subtitle>{{ value.status }}</v-list-item-subtitle>
            </v-list-item>
          </v-list>
        </v-card-text>
      </v-card>
    </v-col>
    <v-col cols="12" md="6">
      <v-card>
        <v-card-title>Resource Usage</v-card-title>
        <v-card-text>
          <template v-if="formattedResourceUsage">
            <p><strong>CPU Usage:</strong> {{ formattedResourceUsage.cpu_usage }}%</p>
            <v-progress-linear
              :model-value="formattedResourceUsage.cpu_usage"
              color="primary"
              height="10"
              class="mb-3"
            ></v-progress-linear>

            <p><strong>Memory Usage:</strong> {{ formattedResourceUsage.memory_used }} / {{ formattedResourceUsage.memory_total }} ({{ formattedResourceUsage.memory_percent }}%)</p>
            <v-progress-linear
              :model-value="formattedResourceUsage.memory_percent"
              color="primary"
              height="10"
              class="mb-3"
            ></v-progress-linear>

            <p><strong>Disk Usage:</strong> {{ formattedResourceUsage.disk_used }} / {{ formattedResourceUsage.disk_total }} ({{ formattedResourceUsage.disk_percent }}%)</p>
            <v-progress-linear
              :model-value="formattedResourceUsage.disk_percent"
              color="primary"
              height="10"
            ></v-progress-linear>
          </template>
        </v-card-text>
      </v-card>
    </v-col>
  </v-row>
</template>

<script setup>
import { computed } from 'vue';

const props = defineProps({
  serviceStatus: {
    type: Object,
    default: () => ({})
  },
  resourceUsage: {
    type: Object,
    default: () => ({})
  }
});

// Computed properties for service status
const servicesList = computed(() => {
  if (!props.serviceStatus) return {};

  // Extract just the service objects (exclude 'overall')
  const services = {};
  if (props.serviceStatus.smbd) services.smbd = props.serviceStatus.smbd;
  if (props.serviceStatus.nmbd) services.nmbd = props.serviceStatus.nmbd;

  return services;
});

// Computed properties for resource usage
const formattedResourceUsage = computed(() => {
  if (!props.resourceUsage) return null;

  // Extract CPU usage
  const cpuUsage = props.resourceUsage.cpu?.total || 0;

  // Extract memory usage
  const memoryTotal = props.resourceUsage.memory?.total || 0;

  // Extract disk usage
  const diskUsed = props.resourceUsage.disk?.used || '0';
  const diskTotal = props.resourceUsage.disk?.total || '0';
  const diskPercent = parseInt(props.resourceUsage.disk?.usage_percent || '0');

  return {
    cpu_usage: cpuUsage,
    memory_used: `${memoryTotal}%`,
    memory_total: '100%',
    memory_percent: memoryTotal,
    disk_used: diskUsed,
    disk_total: diskTotal,
    disk_percent: diskPercent
  };
});
</script>