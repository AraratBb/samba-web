import { ref } from 'vue';

export function useLogs(api, serverId) {
  const logs = ref([]);
  const loading = ref(false);
  const error = ref(null);
  const logService = ref('smbd');
  const logLines = ref(100);

  // Fetch logs
  const fetchLogs = async (service = logService.value, lines = logLines.value) => {
    loading.value = true;
    error.value = null;
    
    try {
      logs.value = await api.sambaService.getLogs(serverId.value, lines, service);
    } catch (err) {
      console.error('Error fetching logs:', err);
      error.value = 'Failed to load logs.';
    } finally {
      loading.value = false;
    }
  };

  // Update log service
  const updateLogService = (service) => {
    logService.value = service;
    fetchLogs(service, logLines.value);
  };

  // Update log lines
  const updateLogLines = (lines) => {
    logLines.value = lines;
    fetchLogs(logService.value, lines);
  };

  return {
    logs,
    logService,
    logLines,
    loading,
    error,
    fetchLogs,
    updateLogService,
    updateLogLines
  };
}