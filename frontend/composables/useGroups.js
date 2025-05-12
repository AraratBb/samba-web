import { ref } from 'vue';

export function useGroups(api, serverId) {
  const groups = ref([]);
  const loading = ref(false);
  const error = ref(null);

  // Fetch groups
  const fetchGroups = async () => {
    loading.value = true;
    error.value = null;
    
    try {
      groups.value = await api.sambaService.getGroups(serverId.value);
    } catch (err) {
      console.error('Error fetching groups:', err);
      error.value = 'Failed to load groups.';
    } finally {
      loading.value = false;
    }
  };

  // Create a new group
  const createGroup = async (groupData) => {
    loading.value = true;
    error.value = null;
    
    try {
      await api.sambaService.createGroup(serverId.value, groupData);
      await fetchGroups();
      return true;
    } catch (err) {
      console.error('Error creating group:', err);
      error.value = 'Failed to create group.';
      return false;
    } finally {
      loading.value = false;
    }
  };

  // Update a group
  const updateGroup = async (groupName, groupData) => {
    loading.value = true;
    error.value = null;
    
    try {
      await api.sambaService.updateGroup(serverId.value, groupName, groupData);
      await fetchGroups();
      return true;
    } catch (err) {
      console.error('Error updating group:', err);
      error.value = 'Failed to update group.';
      return false;
    } finally {
      loading.value = false;
    }
  };

  // Delete a group
  const deleteGroup = async (groupName) => {
    loading.value = true;
    error.value = null;
    
    try {
      await api.sambaService.deleteGroup(serverId.value, groupName);
      await fetchGroups();
      return true;
    } catch (err) {
      console.error('Error deleting group:', err);
      error.value = 'Failed to delete group.';
      return false;
    } finally {
      loading.value = false;
    }
  };

  return {
    groups,
    loading,
    error,
    fetchGroups,
    createGroup,
    updateGroup,
    deleteGroup
  };
}