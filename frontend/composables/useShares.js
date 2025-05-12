import { ref } from 'vue';

export function useShares(api, serverId) {
  const shares = ref([]);
  const loading = ref(false);
  const error = ref(null);

  // Fetch shares
  const fetchShares = async () => {
    loading.value = true;
    error.value = null;
    
    try {
      shares.value = await api.sambaService.getShares(serverId.value);
    } catch (err) {
      console.error('Error fetching shares:', err);
      error.value = 'Failed to load shares.';
    } finally {
      loading.value = false;
    }
  };

  // Create a new share
  const createShare = async (shareData) => {
    loading.value = true;
    error.value = null;
    
    try {
      await api.sambaService.createShare(serverId.value, shareData);
      await fetchShares();
      return true;
    } catch (err) {
      console.error('Error creating share:', err);
      error.value = 'Failed to create share.';
      return false;
    } finally {
      loading.value = false;
    }
  };

  // Update a share
  const updateShare = async (sharePath, shareData) => {
    loading.value = true;
    error.value = null;
    
    try {
      await api.sambaService.updateShare(serverId.value, sharePath, shareData);
      await fetchShares();
      return true;
    } catch (err) {
      console.error('Error updating share:', err);
      error.value = 'Failed to update share.';
      return false;
    } finally {
      loading.value = false;
    }
  };

  // Delete a share
  const deleteShare = async (sharePath) => {
    loading.value = true;
    error.value = null;
    
    try {
      await api.sambaService.deleteShare(serverId.value, sharePath);
      await fetchShares();
      return true;
    } catch (err) {
      console.error('Error deleting share:', err);
      error.value = 'Failed to delete share.';
      return false;
    } finally {
      loading.value = false;
    }
  };

  return {
    shares,
    loading,
    error,
    fetchShares,
    createShare,
    updateShare,
    deleteShare
  };
}