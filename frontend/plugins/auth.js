// Authentication plugin for Nuxt

import { authService } from '~/services/api';

export default defineNuxtPlugin((nuxtApp) => {
  // Create a reactive state for authentication
  const auth = reactive({
    user: null,
    isLoggedIn: false,
    loading: false,
    error: null
  });

  // Initialize auth state from localStorage on client-side
  if (process.client) {
    const token = localStorage.getItem('token');
    const user = localStorage.getItem('user');
    
    if (token && user) {
      auth.isLoggedIn = true;
      auth.user = JSON.parse(user);
    }
  }

  // Authentication methods
  const login = async (username, password) => {
    auth.loading = true;
    auth.error = null;
    
    try {
      const response = await authService.login(username, password);
      auth.isLoggedIn = true;
      auth.user = { username };
      return response;
    } catch (error) {
      auth.error = error;
      throw error;
    } finally {
      auth.loading = false;
    }
  };

  const register = async (userData) => {
    auth.loading = true;
    auth.error = null;
    
    try {
      return await authService.register(userData);
    } catch (error) {
      auth.error = error;
      throw error;
    } finally {
      auth.loading = false;
    }
  };

  const logout = async () => {
    auth.loading = true;
    auth.error = null;
    
    try {
      await authService.logout();
      auth.isLoggedIn = false;
      auth.user = null;
    } catch (error) {
      auth.error = error;
      throw error;
    } finally {
      auth.loading = false;
    }
  };

  // Provide auth state and methods to the app
  return {
    provide: {
      auth: {
        state: auth,
        login,
        register,
        logout
      }
    }
  };
});