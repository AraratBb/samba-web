// API service for making HTTP requests to the backend

// Base URL for API requests
const API_BASE_URL = 'http://localhost:8000/api'
const AUTH_TOKEN_URL = 'http://localhost:8000/api-token-auth/'

// Helper function to handle API responses
const handleResponse = async response => {
  // Check if response has content
  const contentType = response.headers.get('content-type')

  // If the response is 204 No Content or doesn't have a content-type header, return empty object
  if (response.status === 204 || !contentType) {
    return {}
  }

  // Only parse as JSON if the content type is JSON
  const data = contentType && contentType.includes('application/json') ? await response.json() : {}

  if (!response.ok) {
    // If the response is not OK, throw an error with the response data
    const error = (data && data.detail) || response.statusText
    return Promise.reject(error)
  }

  return data
}

// Authentication service
export const authService = {
  // Login user
  async login(username, password) {
    const response = await fetch(AUTH_TOKEN_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    })

    const data = await handleResponse(response)

    // Store user token in localStorage
    if (data.token) {
      localStorage.setItem('token', data.token)
      localStorage.setItem('user', JSON.stringify({ username }))
    }

    return data
  },

  // Register user
  async register(userData) {
    const response = await fetch(`${API_BASE_URL}/auth/register/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(userData)
    })

    return handleResponse(response)
  },

  // Logout user
  async logout() {
    // Get token from localStorage
    const token = localStorage.getItem('token')

    if (token) {
      const response = await fetch(`${API_BASE_URL}/auth/logout/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Token ${token}`
        }
      })

      // Clear user data from localStorage
      localStorage.removeItem('token')
      localStorage.removeItem('user')

      return handleResponse(response)
    }

    // If no token, just clear localStorage
    localStorage.removeItem('token')
    localStorage.removeItem('user')

    return { detail: 'Successfully logged out.' }
  },

  // Check if user is logged in
  isLoggedIn() {
    return !!localStorage.getItem('token')
  },

  // Get current user
  getCurrentUser() {
    const user = localStorage.getItem('user')
    return user ? JSON.parse(user) : null
  },

  // Get auth header
  getAuthHeader() {
    const token = localStorage.getItem('token')
    return token ? { Authorization: `Token ${token}` } : {}
  }
}

// Server Connection service
export const serverConnectionService = {
  // Get all server connections for the current user
  async getAll() {
    const response = await fetch(`${API_BASE_URL}/server-connections/`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
        ...authService.getAuthHeader()
      }
    })

    return handleResponse(response)
  },

  // Get a specific server connection
  async getById(id) {
    const response = await fetch(`${API_BASE_URL}/server-connections/${id}/`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
        ...authService.getAuthHeader()
      }
    })

    return handleResponse(response)
  },

  // Create a new server connection
  async create(connectionData) {
    const response = await fetch(`${API_BASE_URL}/server-connections/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...authService.getAuthHeader()
      },
      body: JSON.stringify(connectionData)
    })

    return handleResponse(response)
  },

  // Update a server connection
  async update(id, connectionData) {
    const response = await fetch(`${API_BASE_URL}/server-connections/${id}/`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        ...authService.getAuthHeader()
      },
      body: JSON.stringify(connectionData)
    })

    return handleResponse(response)
  },

  // Delete a server connection
  async delete(id) {
    const response = await fetch(`${API_BASE_URL}/server-connections/${id}/`, {
      method: 'DELETE',
      headers: {
        'Content-Type': 'application/json',
        ...authService.getAuthHeader()
      }
    })

    return handleResponse(response)
  }
}

// Samba Service
export const sambaService = {
  // Get service status
  async getServiceStatus(serverConnectionId) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/system/${serverConnectionId}/service_status/`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        }
      }
    )

    return handleResponse(response)
  },

  // Get users
  async getUsers(serverConnectionId) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/users/${serverConnectionId}/users/`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        }
      }
    )

    return handleResponse(response)
  },

  // Get groups
  async getGroups(serverConnectionId) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/groups/${serverConnectionId}/groups/`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        }
      }
    )

    return handleResponse(response)
  },

  // Get shares
  async getShares(serverConnectionId) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/shares/${serverConnectionId}/shares/`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        }
      }
    )

    return handleResponse(response)
  },

  // Get connected sessions
  async getConnectedSessions(serverConnectionId) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/system/${serverConnectionId}/connected_sessions/`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        }
      }
    )

    return handleResponse(response)
  },

  // Get resource usage
  async getResourceUsage(serverConnectionId) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/system/${serverConnectionId}/resource_usage/`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        }
      }
    )

    return handleResponse(response)
  },

  // Get logs
  async getLogs(serverConnectionId, lines = 100, service = 'smbd') {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/system/${serverConnectionId}/logs/?lines=${lines}&service=${service}`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        }
      }
    )

    return handleResponse(response)
  },

  // Get Samba configuration
  async getSambaConfig(serverConnectionId) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/system/${serverConnectionId}/samba_config/`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        }
      }
    )

    return handleResponse(response)
  },

  // Create a new user
  async createUser(serverConnectionId, userData) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/users/${serverConnectionId}/users_create/`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        },
        body: JSON.stringify(userData)
      }
    )

    return handleResponse(response)
  },

  // Update a user
  async updateUser(serverConnectionId, username, userData) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/users/${serverConnectionId}/users/${username}/`,
      {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        },
        body: JSON.stringify(userData)
      }
    )

    return handleResponse(response)
  },

  // Delete a user
  async deleteUser(serverConnectionId, username) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/users/${serverConnectionId}/users/${username}/`,
      {
        method: 'DELETE',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        }
      }
    )

    return handleResponse(response)
  },

  // Create a new group
  async createGroup(serverConnectionId, groupData) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/groups/${serverConnectionId}/groups_create/`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        },
        body: JSON.stringify(groupData)
      }
    )

    return handleResponse(response)
  },

  // Update a group
  async updateGroup(serverConnectionId, groupName, groupData) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/groups/${serverConnectionId}/groups/${groupName}/`,
      {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        },
        body: JSON.stringify(groupData)
      }
    )

    return handleResponse(response)
  },

  // Delete a group
  async deleteGroup(serverConnectionId, groupName) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/groups/${serverConnectionId}/groups/${groupName}/`,
      {
        method: 'DELETE',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        }
      }
    )

    return handleResponse(response)
  },

  // Create a new directory
  async createShare(serverConnectionId, shareData) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/shares/${serverConnectionId}/shares_create/`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        },
        body: JSON.stringify(shareData)
      }
    )

    return handleResponse(response)
  },

  // Update a share
  async updateShare(serverConnectionId, sharePath, shareData) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/shares/${serverConnectionId}/shares/${encodeURIComponent(sharePath)}/`,
      {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        },
        body: JSON.stringify(shareData)
      }
    )

    return handleResponse(response)
  },

  // Delete a directory
  async deleteShare(serverConnectionId, sharePath) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/shares/${serverConnectionId}/shares/${encodeURIComponent(sharePath)}/`,
      {
        method: 'DELETE',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        }
      }
    )

    return handleResponse(response)
  },

  // Get file tree for a share
  async getFileTree(serverConnectionId, shareId) {
    const response = await fetch(
      `${API_BASE_URL}/samba-service/shares/${serverConnectionId}/shares/${shareId}/file-tree/`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          ...authService.getAuthHeader()
        }
      }
    )

    return handleResponse(response)
  },

  // Download a zip archive of a share
  downloadShareZip(serverConnectionId, shareId) {
    // Create the URL for the download endpoint
    const url = `${API_BASE_URL}/samba-service/shares/${serverConnectionId}/shares/${shareId}/download-zip/`

    // Add the auth token to the URL as a query parameter
    const token = localStorage.getItem('token')
    const urlWithAuth = token ? `${url}?token=${token}` : url

    // Redirect the browser to the download URL
    window.location.href = urlWithAuth
  }
}

// Export default API service
export default {
  auth: authService,
  serverConnection: serverConnectionService,
  sambaService: sambaService
}
