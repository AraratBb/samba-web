import { ref, computed } from 'vue';

export function useServiceStatus(api, serverId) {
  const serviceStatus = ref(null);
  const loading = ref(false);
  const error = ref(null);

  // Computed property to check if service is running
  const isServiceRunning = computed(() => {
    // Check if status is "running" or if both smbd and nmbd are running
    return serviceStatus.value?.status === "running" || 
           (serviceStatus.value?.smbd_running === true && serviceStatus.value?.nmbd_running === true);
  });

  // Fetch service status
  const fetchServiceStatus = async () => {
    loading.value = true;
    error.value = null;

    try {
      serviceStatus.value = await api.sambaService.getServiceStatus(serverId.value);
    } catch (err) {
      console.error('Error fetching service status:', err);
      error.value = 'Failed to load service status.';
    } finally {
      loading.value = false;
    }
  };

  return {
    serviceStatus,
    isServiceRunning,
    loading,
    error,
    fetchServiceStatus
  };
}
