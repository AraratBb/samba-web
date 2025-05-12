import { ref } from 'vue';

export function useUsers(api, serverId) {
  const users = ref([]);
  const loading = ref(false);
  const error = ref(null);

  // Fetch users
  const fetchUsers = async () => {
    loading.value = true;
    error.value = null;
    
    try {
      users.value = await api.sambaService.getUsers(serverId.value);
    } catch (err) {
      console.error('Error fetching users:', err);
      error.value = 'Failed to load users.';
    } finally {
      loading.value = false;
    }
  };

  // Create a new user
  const createUser = async (userData) => {
    loading.value = true;
    error.value = null;
    
    try {
      await api.sambaService.createUser(serverId.value, userData);
      await fetchUsers();
      return true;
    } catch (err) {
      console.error('Error creating user:', err);
      error.value = 'Failed to create user.';
      return false;
    } finally {
      loading.value = false;
    }
  };

  // Update a user
  const updateUser = async (username, userData) => {
    loading.value = true;
    error.value = null;
    
    try {
      await api.sambaService.updateUser(serverId.value, username, userData);
      await fetchUsers();
      return true;
    } catch (err) {
      console.error('Error updating user:', err);
      error.value = 'Failed to update user.';
      return false;
    } finally {
      loading.value = false;
    }
  };

  // Delete a user
  const deleteUser = async (username) => {
    loading.value = true;
    error.value = null;
    
    try {
      await api.sambaService.deleteUser(serverId.value, username);
      await fetchUsers();
      return true;
    } catch (err) {
      console.error('Error deleting user:', err);
      error.value = 'Failed to delete user.';
      return false;
    } finally {
      loading.value = false;
    }
  };

  return {
    users,
    loading,
    error,
    fetchUsers,
    createUser,
    updateUser,
    deleteUser
  };
}