// API service for making HTTP requests to the backend

// Base URL for API requests
const API_BASE_URL = 'http://localhost:8000/api';
const AUTH_TOKEN_URL = 'http://localhost:8000/api-token-auth/';

// Helper function to handle API responses
const handleResponse = async (response) => {
  const data = await response.json();
  
  if (!response.ok) {
    // If the response is not OK, throw an error with the response data
    const error = (data && data.detail) || response.statusText;
    return Promise.reject(error);
  }
  
  return data;
};

// Authentication service
export const authService = {
  // Login user
  async login(username, password) {
    const response = await fetch(AUTH_TOKEN_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });
    
    const data = await handleResponse(response);
    
    // Store user token in localStorage
    if (data.token) {
      localStorage.setItem('token', data.token);
      localStorage.setItem('user', JSON.stringify({ username }));
    }
    
    return data;
  },
  
  // Register user
  async register(userData) {
    const response = await fetch(`${API_BASE_URL}/auth/register/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(userData)
    });
    
    return handleResponse(response);
  },
  
  // Logout user
  async logout() {
    // Get token from localStorage
    const token = localStorage.getItem('token');
    
    if (token) {
      const response = await fetch(`${API_BASE_URL}/auth/logout/`, {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Authorization': `Token ${token}`
        }
      });
      
      // Clear user data from localStorage
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      
      return handleResponse(response);
    }
    
    // If no token, just clear localStorage
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    
    return { detail: 'Successfully logged out.' };
  },
  
  // Check if user is logged in
  isLoggedIn() {
    return !!localStorage.getItem('token');
  },
  
  // Get current user
  getCurrentUser() {
    const user = localStorage.getItem('user');
    return user ? JSON.parse(user) : null;
  },
  
  // Get auth header
  getAuthHeader() {
    const token = localStorage.getItem('token');
    return token ? { 'Authorization': `Token ${token}` } : {};
  }
};

// Export default API service
export default {
  auth: authService
};