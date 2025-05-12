import { ref } from 'vue';

export function useServerConnection(api, serverId) {
  const serverConnection = ref(null);
  const loading = ref(false);
  const error = ref(null);

  // Fetch server connection details
  const fetchServerConnection = async () => {
    loading.value = true;
    error.value = null;
    
    try {
      serverConnection.value = await api.serverConnection.getById(serverId.value);
    } catch (err) {
      console.error('Error fetching server connection:', err);
      error.value = 'Failed to load server connection details.';
    } finally {
      loading.value = false;
    }
  };

  return {
    serverConnection,
    loading,
    error,
    fetchServerConnection
  };
}