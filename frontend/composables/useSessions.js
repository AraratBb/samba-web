import { ref } from 'vue';

export function useSessions(api, serverId) {
  const connectedSessions = ref([]);
  const loading = ref(false);
  const error = ref(null);

  // Fetch connected sessions
  const fetchConnectedSessions = async () => {
    loading.value = true;
    error.value = null;
    
    try {
      connectedSessions.value = await api.sambaService.getConnectedSessions(serverId.value);
    } catch (err) {
      console.error('Error fetching connected sessions:', err);
      error.value = 'Failed to load connected sessions.';
    } finally {
      loading.value = false;
    }
  };

  return {
    connectedSessions,
    loading,
    error,
    fetchConnectedSessions
  };
}