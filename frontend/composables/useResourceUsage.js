import { ref, computed } from 'vue';

export function useResourceUsage(api, serverId) {
  const resourceUsage = ref(null);
  const loading = ref(false);
  const error = ref(null);

  // Computed property for formatted resource usage
  const formattedResourceUsage = computed(() => {
    if (!resourceUsage.value) return null;

    // Extract CPU usage
    const cpuUsage = resourceUsage.value.cpu?.total || 0;

    // Extract memory usage
    const memoryTotal = resourceUsage.value.memory?.total || 0;

    // Extract disk usage
    const diskUsed = resourceUsage.value.disk?.used || '0';
    const diskTotal = resourceUsage.value.disk?.total || '0';
    const diskPercent = parseInt(resourceUsage.value.disk?.usage_percent || '0');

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

  // Fetch resource usage
  const fetchResourceUsage = async () => {
    loading.value = true;
    error.value = null;
    
    try {
      resourceUsage.value = await api.sambaService.getResourceUsage(serverId.value);
    } catch (err) {
      console.error('Error fetching resource usage:', err);
      error.value = 'Failed to load resource usage.';
    } finally {
      loading.value = false;
    }
  };

  return {
    resourceUsage,
    formattedResourceUsage,
    loading,
    error,
    fetchResourceUsage
  };
}