<template>
  <v-container>
    <v-alert v-if="error" type="error" class="mb-4">
      {{ error }}
    </v-alert>

    <div v-if="loading" class="d-flex justify-center my-5">
      <v-progress-circular indeterminate color="primary"></v-progress-circular>
    </div>

    <template v-else>
      <!-- Server Connection Header -->
      <v-row>
        <v-col cols="12">
          <v-card class="mb-4">
            <v-card-title class="d-flex align-center">
              <v-btn icon variant="text" class="mr-2" @click="navigateTo('/')">
                <v-icon>mdi-arrow-left</v-icon>
              </v-btn>
              <span>{{ serverConnection?.name || 'Server' }}</span>
              <v-chip class="ml-4" :color="isServiceRunning ? 'success' : 'error'" size="small">
                {{ isServiceRunning ? 'Running' : 'Stopped' }}
              </v-chip>
              <v-spacer></v-spacer>
              <v-btn color="primary" @click="refreshData">
                <v-icon>mdi-refresh</v-icon>
              </v-btn>
            </v-card-title>
            <v-card-subtitle>{{ serverConnection?.host }}</v-card-subtitle>
          </v-card>
        </v-col>
      </v-row>

      <!-- Tabs for different sections -->
      <v-tabs v-model="activeTab" bg-color="primary">
        <v-tab value="overview">Overview</v-tab>
        <v-tab value="users">Users</v-tab>
        <v-tab value="groups">Groups</v-tab>
        <v-tab value="directories">Directories</v-tab>
        <v-tab value="sessions">Sessions</v-tab>
        <v-tab value="logs">Logs</v-tab>
      </v-tabs>

      <v-window v-model="activeTab" class="mt-4">
        <!-- Overview Tab -->
        <v-window-item value="overview">
          <v-row>
            <v-col cols="12" md="6">
              <v-card>
                <v-card-title>Service Status</v-card-title>
                <v-card-text>
                  <v-list>
                    <v-list-item v-for="(value, key) in servicesList" :key="key">
                      <template v-slot:prepend>
                        <v-icon :color="value.active ? 'success' : 'error'">
                          {{ value.active ? 'mdi-check-circle' : 'mdi-alert-circle' }}
                        </v-icon>
                      </template>
                      <v-list-item-title>{{ key }}</v-list-item-title>
                      <v-list-item-subtitle>{{ value.status }}</v-list-item-subtitle>
                    </v-list-item>
                  </v-list>
                </v-card-text>
              </v-card>
            </v-col>
            <v-col cols="12" md="6">
              <v-card>
                <v-card-title>Resource Usage</v-card-title>
                <v-card-text>
                  <template v-if="formattedResourceUsage">
                    <p><strong>CPU Usage:</strong> {{ formattedResourceUsage.cpu_usage }}%</p>
                    <v-progress-linear
                      :model-value="formattedResourceUsage.cpu_usage"
                      color="primary"
                      height="10"
                      class="mb-3"
                    ></v-progress-linear>

                    <p><strong>Memory Usage:</strong> {{ formattedResourceUsage.memory_used }} / {{ formattedResourceUsage.memory_total }} ({{ formattedResourceUsage.memory_percent }}%)</p>
                    <v-progress-linear
                      :model-value="formattedResourceUsage.memory_percent"
                      color="primary"
                      height="10"
                      class="mb-3"
                    ></v-progress-linear>

                    <p><strong>Disk Usage:</strong> {{ formattedResourceUsage.disk_used }} / {{ formattedResourceUsage.disk_total }} ({{ formattedResourceUsage.disk_percent }}%)</p>
                    <v-progress-linear
                      :model-value="formattedResourceUsage.disk_percent"
                      color="primary"
                      height="10"
                    ></v-progress-linear>
                  </template>
                </v-card-text>
              </v-card>
            </v-col>
          </v-row>
        </v-window-item>

        <!-- Users Tab -->
        <v-window-item value="users">
          <v-card>
            <v-card-title class="d-flex align-center">
              <span>Samba Users</span>
              <v-spacer></v-spacer>
              <v-btn color="primary" prepend-icon="mdi-account-plus">
                Add User
              </v-btn>
            </v-card-title>
            <v-card-text>
              <v-table>
                <thead>
                  <tr>
                    <th>Username</th>
                    <th>Full Name</th>
                    <th>Description</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="user in users" :key="user.username">
                    <td>{{ user.username }}</td>
                    <td>{{ user.full_name || '-' }}</td>
                    <td>{{ user.description || '-' }}</td>
                    <td>
                      <v-btn icon variant="text" size="small">
                        <v-icon>mdi-pencil</v-icon>
                      </v-btn>
                      <v-btn icon variant="text" size="small" color="error">
                        <v-icon>mdi-delete</v-icon>
                      </v-btn>
                    </td>
                  </tr>
                  <tr v-if="!users || users.length === 0">
                    <td colspan="4" class="text-center">No users found</td>
                  </tr>
                </tbody>
              </v-table>
            </v-card-text>
          </v-card>
        </v-window-item>

        <!-- Groups Tab -->
        <v-window-item value="groups">
          <v-card>
            <v-card-title class="d-flex align-center">
              <span>Samba Groups</span>
              <v-spacer></v-spacer>
              <v-btn color="primary" prepend-icon="mdi-account-group">
                Add Group
              </v-btn>
            </v-card-title>
            <v-card-text>
              <v-table>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Description</th>
                    <th>Members</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="group in groups" :key="group.name">
                    <td>{{ group.name }}</td>
                    <td>{{ group.description || '-' }}</td>
                    <td>{{ group.members?.join(', ') || '-' }}</td>
                    <td>
                      <v-btn icon variant="text" size="small">
                        <v-icon>mdi-pencil</v-icon>
                      </v-btn>
                      <v-btn icon variant="text" size="small" color="error">
                        <v-icon>mdi-delete</v-icon>
                      </v-btn>
                    </td>
                  </tr>
                  <tr v-if="!groups || groups.length === 0">
                    <td colspan="4" class="text-center">No groups found</td>
                  </tr>
                </tbody>
              </v-table>
            </v-card-text>
          </v-card>
        </v-window-item>

        <!-- Directories Tab -->
        <v-window-item value="directories">
          <v-card>
            <v-card-title class="d-flex align-center">
              <span>Samba Directories</span>
              <v-spacer></v-spacer>
              <v-btn color="primary" prepend-icon="mdi-folder-plus">
                Add Directory
              </v-btn>
            </v-card-title>
            <v-card-text>
              <v-table>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Path</th>
                    <th>Permission</th>
                    <th>Public</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="dir in directories" :key="dir.path">
                    <td>{{ dir.name }}</td>
                    <td>{{ dir.path }}</td>
                    <td>{{ dir.permission }}</td>
                    <td>{{ dir.public ? 'Yes' : 'No' }}</td>
                    <td>
                      <v-btn icon variant="text" size="small">
                        <v-icon>mdi-pencil</v-icon>
                      </v-btn>
                      <v-btn icon variant="text" size="small" color="error">
                        <v-icon>mdi-delete</v-icon>
                      </v-btn>
                    </td>
                  </tr>
                  <tr v-if="!directories || directories.length === 0">
                    <td colspan="5" class="text-center">No directories found</td>
                  </tr>
                </tbody>
              </v-table>
            </v-card-text>
          </v-card>
        </v-window-item>

        <!-- Sessions Tab -->
        <v-window-item value="sessions">
          <v-card>
            <v-card-title>Connected Sessions</v-card-title>
            <v-card-text>
              <v-table>
                <thead>
                  <tr>
                    <th>User</th>
                    <th>Client</th>
                    <th>Connected Since</th>
                    <th>Protocol</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(session, index) in connectedSessions" :key="index">
                    <td>{{ session.username }}</td>
                    <td>{{ session.client }}</td>
                    <td>{{ session.connected_since }}</td>
                    <td>{{ session.protocol }}</td>
                  </tr>
                  <tr v-if="!connectedSessions || connectedSessions.length === 0">
                    <td colspan="4" class="text-center">No active sessions</td>
                  </tr>
                </tbody>
              </v-table>
            </v-card-text>
          </v-card>
        </v-window-item>

        <!-- Logs Tab -->
        <v-window-item value="logs">
          <v-card>
            <v-card-title class="d-flex align-center">
              <span>Samba Logs</span>
              <v-spacer></v-spacer>
              <v-select
                v-model="logService"
                :items="['smbd', 'nmbd']"
                label="Service"
                density="compact"
                class="ml-2"
                style="max-width: 150px"
                @update:model-value="fetchLogs"
              ></v-select>
              <v-select
                v-model="logLines"
                :items="[50, 100, 200, 500]"
                label="Lines"
                density="compact"
                class="ml-2"
                style="max-width: 150px"
                @update:model-value="fetchLogs"
              ></v-select>
            </v-card-title>
            <v-card-text>
              <v-sheet class="bg-grey-lighten-4 pa-4" rounded style="font-family: monospace; white-space: pre-wrap; overflow-x: auto">
                {{ logs?.join('\n') || 'No logs available' }}
              </v-sheet>
            </v-card-text>
          </v-card>
        </v-window-item>
      </v-window>
    </template>
  </v-container>
</template>

<script setup>
import { useNuxtApp } from '#app';
import { ref, computed, onMounted, watch } from 'vue';
import { useRoute } from 'vue-router';

definePageMeta({
  layout: 'default'
});

const { $auth, $api } = useNuxtApp();
const route = useRoute();
const serverId = computed(() => route.params.id);

// Check if user is logged in
const isLoggedIn = computed(() => $auth.state.isLoggedIn);

// Computed properties for service status
const isServiceRunning = computed(() => serviceStatus.value?.overall?.active || false);

const servicesList = computed(() => {
  if (!serviceStatus.value) return {};

  // Extract just the service objects (exclude 'overall')
  const services = {};
  if (serviceStatus.value.smbd) services.smbd = serviceStatus.value.smbd;
  if (serviceStatus.value.nmbd) services.nmbd = serviceStatus.value.nmbd;

  return services;
});

// Computed properties for resource usage
const formattedResourceUsage = computed(() => {
  if (!resourceUsage.value) return null;

  // Extract CPU usage
  const cpuUsage = resourceUsage.value.cpu?.total || 0;

  // Extract memory usage
  const memoryTotal = resourceUsage.value.memory?.total || 0;

  // Extract disk usage
  const diskUsed = resourceUsage.value.disk?.used || '0';
  const diskTotal = resourceUsage.value.disk?.total || '0';
  const diskPercent = parseInt(resourceUsage.value.disk?.usage_percent || '0');

  return {
    cpu_usage: cpuUsage,
    memory_used: `${memoryTotal}%`,
    memory_total: '100%',
    memory_percent: memoryTotal,
    disk_used: diskUsed,
    disk_total: diskTotal,
    disk_percent: diskPercent
  };
});

// Data
const loading = ref(true);
const error = ref(null);
const serverConnection = ref(null);
const serviceStatus = ref(null);
const resourceUsage = ref(null);
const users = ref([]);
const groups = ref([]);
const directories = ref([]);
const connectedSessions = ref([]);
const logs = ref([]);

// UI state
const activeTab = ref('overview');
const logService = ref('smbd');
const logLines = ref(100);

// Fetch server connection details
const fetchServerConnection = async () => {
  try {
    serverConnection.value = await $api.serverConnection.getById(serverId.value);
  } catch (err) {
    console.error('Error fetching server connection:', err);
    error.value = 'Failed to load server connection details.';
  }
};

// Fetch service status
const fetchServiceStatus = async () => {
  try {
    serviceStatus.value = await $api.sambaService.getServiceStatus(serverId.value);
  } catch (err) {
    console.error('Error fetching service status:', err);
    error.value = 'Failed to load service status.';
  }
};

// Fetch resource usage
const fetchResourceUsage = async () => {
  try {
    resourceUsage.value = await $api.sambaService.getResourceUsage(serverId.value);
  } catch (err) {
    console.error('Error fetching resource usage:', err);
    error.value = 'Failed to load resource usage.';
  }
};

// Fetch users
const fetchUsers = async () => {
  try {
    users.value = await $api.sambaService.getUsers(serverId.value);
  } catch (err) {
    console.error('Error fetching users:', err);
    error.value = 'Failed to load users.';
  }
};

// Fetch groups
const fetchGroups = async () => {
  try {
    groups.value = await $api.sambaService.getGroups(serverId.value);
  } catch (err) {
    console.error('Error fetching groups:', err);
    error.value = 'Failed to load groups.';
  }
};

// Fetch directories
const fetchDirectories = async () => {
  try {
    directories.value = await $api.sambaService.getDirectories(serverId.value);
  } catch (err) {
    console.error('Error fetching directories:', err);
    error.value = 'Failed to load directories.';
  }
};

// Fetch connected sessions
const fetchConnectedSessions = async () => {
  try {
    connectedSessions.value = await $api.sambaService.getConnectedSessions(serverId.value);
  } catch (err) {
    console.error('Error fetching connected sessions:', err);
    error.value = 'Failed to load connected sessions.';
  }
};

// Fetch logs
const fetchLogs = async () => {
  try {
    logs.value = await $api.sambaService.getLogs(serverId.value, logLines.value, logService.value);
  } catch (err) {
    console.error('Error fetching logs:', err);
    error.value = 'Failed to load logs.';
  }
};

// Refresh all data
const refreshData = async () => {
  loading.value = true;
  error.value = null;

  try {
    await Promise.all([
      fetchServerConnection(),
      fetchServiceStatus(),
      fetchResourceUsage(),
      fetchUsers(),
      fetchGroups(),
      fetchDirectories(),
      fetchConnectedSessions(),
      fetchLogs()
    ]);
  } catch (err) {
    console.error('Error refreshing data:', err);
    error.value = 'Failed to refresh data.';
  } finally {
    loading.value = false;
  }
};

// Watch for tab changes to load data as needed
watch(activeTab, (newTab) => {
  if (newTab === 'logs' && (!logs.value || logs.value.length === 0)) {
    fetchLogs();
  }
});

// Redirect to login if not logged in and load data
onMounted(() => {
  if (!isLoggedIn.value) {
    navigateTo('/login');
  } else {
    refreshData();
  }
});
</script>
