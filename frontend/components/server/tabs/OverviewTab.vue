<template>
  <v-row>
    <v-col cols="12" md="6">
      <v-card>
        <v-card-title>Статус сервиса</v-card-title>
        <v-card-text>
          <v-list>
            <v-list-item v-for="(value, key) in servicesList" :key="key">
              <template #prepend>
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
        <v-card-title>Использование ресурсов</v-card-title>
        <v-card-text>
          <template v-if="formattedResourceUsage">
            <p><strong>Использование CPU:</strong> {{ formattedResourceUsage.cpu_usage }}%</p>
            <v-progress-linear
              :model-value="formattedResourceUsage.cpu_usage"
              color="primary"
              height="10"
              class="mb-3"
            />

            <p>
              <strong>Использование памяти:</strong> {{ formattedResourceUsage.memory_used }} /
              {{ formattedResourceUsage.memory_total }} ({{
                formattedResourceUsage.memory_percent
              }}%)
            </p>
            <v-progress-linear
              :model-value="formattedResourceUsage.memory_percent"
              color="primary"
              height="10"
              class="mb-3"
            />

            <p>
              <strong>Использование диска:</strong> {{ formattedResourceUsage.disk_used }} /
              {{ formattedResourceUsage.disk_total }} ({{ formattedResourceUsage.disk_percent }}%)
            </p>
            <v-progress-linear
              :model-value="formattedResourceUsage.disk_percent"
              color="primary"
              height="10"
            />
          </template>
        </v-card-text>
      </v-card>
    </v-col>
  </v-row>
</template>

<script setup>
  import { computed } from 'vue'

  const props = defineProps({
    serviceStatus: {
      type: Object,
      default: () => ({})
    },
    resourceUsage: {
      type: Object,
      default: () => ({})
    }
  })

  // Computed properties for service status
  const servicesList = computed(() => {
    if (!props.serviceStatus) return {}

    // Create service objects based on the backend response
    const services = {
      smbd: {
        active: props.serviceStatus.smbd_running === true,
        status: props.serviceStatus.smbd_running ? 'Running' : 'Stopped'
      },
      nmbd: {
        active: props.serviceStatus.nmbd_running === true,
        status: props.serviceStatus.nmbd_running ? 'Running' : 'Stopped'
      }
    }

    return services
  })

  // Computed properties for resource usage
  const formattedResourceUsage = computed(() => {
    if (!props.resourceUsage) return null

    // Extract CPU usage
    const cpuUsage = props.resourceUsage.cpu?.usage || 0

    // Extract memory usage
    const memoryTotal = props.resourceUsage.memory?.total || 0
    const memoryUsed = props.resourceUsage.memory?.used || 0
    const memoryPercent = props.resourceUsage.memory?.usage || 0

    // Extract disk usage
    const diskUsed = props.resourceUsage.disk?.used || '0'
    const diskTotal = props.resourceUsage.disk?.total || '0'
    const diskPercent = props.resourceUsage.disk?.usage || 0

    return {
      cpu_usage: parseFloat(cpuUsage.toFixed(1)),
      memory_used: `${memoryUsed} MB`,
      memory_total: `${memoryTotal} MB`,
      memory_percent: parseFloat(memoryPercent.toFixed(1)),
      disk_used: diskUsed,
      disk_total: diskTotal,
      disk_percent: parseFloat(diskPercent.toFixed(1))
    }
  })
</script>
