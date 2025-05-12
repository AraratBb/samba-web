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
        <v-tab value="shares">Shares</v-tab>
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
              <v-btn color="primary" prepend-icon="mdi-account-plus" @click="openAddUserDialog">
                Add User
              </v-btn>
            </v-card-title>
            <v-card-text>
              <v-text-field
                v-model="userSearch"
                prepend-icon="mdi-magnify"
                label="Search"
                single-line
                hide-details
                class="mb-4"
              ></v-text-field>
              <v-data-table
                :headers="userHeaders"
                :items="users"
                :search="userSearch"
                class="elevation-1"
                fixed-header
                height="300px"
                hide-default-footer
                density="compact"
                item-value="username"
              >
                <template v-slot:item.actions="{ item }">
                  <v-btn icon variant="text" size="small" @click="openEditUserDialog(item)">
                    <v-icon>mdi-pencil</v-icon>
                  </v-btn>
                  <v-btn icon variant="text" size="small" color="error" @click="openDeleteUserDialog(item)">
                    <v-icon>mdi-delete</v-icon>
                  </v-btn>
                </template>
                <template v-slot:no-data>
                  <div class="text-center">No users found</div>
                </template>
              </v-data-table>
            </v-card-text>
          </v-card>

          <!-- Add User Dialog -->
          <v-dialog v-model="addUserDialog" max-width="500px">
            <v-card>
              <v-card-title>Add User</v-card-title>
              <v-card-text>
                <v-form ref="addUserForm" v-model="addUserFormValid">
                  <v-text-field
                    v-model="editedUser.username"
                    label="Username"
                    required
                    :rules="[v => !!v || 'Username is required']"
                  ></v-text-field>
                  <v-text-field
                    v-model="editedUser.password"
                    label="Password"
                    type="password"
                    required
                    :rules="[v => !!v || 'Password is required']"
                  ></v-text-field>
                  <v-text-field
                    v-model="editedUser.full_name"
                    label="Full Name"
                  ></v-text-field>
                  <v-text-field
                    v-model="editedUser.description"
                    label="Description"
                  ></v-text-field>
                </v-form>
              </v-card-text>
              <v-card-actions>
                <v-spacer></v-spacer>
                <v-btn color="blue-darken-1" variant="text" @click="closeUserDialog">Cancel</v-btn>
                <v-btn color="blue-darken-1" variant="text" @click="saveUser" :disabled="!addUserFormValid">Save</v-btn>
              </v-card-actions>
            </v-card>
          </v-dialog>

          <!-- Edit User Dialog -->
          <v-dialog v-model="editUserDialog" max-width="500px">
            <v-card>
              <v-card-title>Edit User</v-card-title>
              <v-card-text>
                <v-form ref="editUserForm" v-model="editUserFormValid">
                  <v-text-field
                    v-model="editedUser.username"
                    label="Username"
                    disabled
                  ></v-text-field>
                  <v-text-field
                    v-model="editedUser.password"
                    label="Password"
                    type="password"
                    placeholder="Leave blank to keep current password"
                  ></v-text-field>
                  <v-text-field
                    v-model="editedUser.full_name"
                    label="Full Name"
                  ></v-text-field>
                  <v-text-field
                    v-model="editedUser.description"
                    label="Description"
                  ></v-text-field>
                </v-form>
              </v-card-text>
              <v-card-actions>
                <v-spacer></v-spacer>
                <v-btn color="blue-darken-1" variant="text" @click="closeUserDialog">Cancel</v-btn>
                <v-btn color="blue-darken-1" variant="text" @click="saveUser" :disabled="!editUserFormValid">Save</v-btn>
              </v-card-actions>
            </v-card>
          </v-dialog>

          <!-- Delete User Dialog -->
          <v-dialog v-model="deleteUserDialog" max-width="500px">
            <v-card>
              <v-card-title>Delete User</v-card-title>
              <v-card-text>
                Are you sure you want to delete the user "{{ editedUser.username }}"?
                This action cannot be undone.
              </v-card-text>
              <v-card-actions>
                <v-spacer></v-spacer>
                <v-btn color="blue-darken-1" variant="text" @click="closeUserDialog">Cancel</v-btn>
                <v-btn color="red-darken-1" variant="text" @click="deleteUser">Delete</v-btn>
              </v-card-actions>
            </v-card>
          </v-dialog>
        </v-window-item>

        <!-- Groups Tab -->
        <v-window-item value="groups">
          <v-card>
            <v-card-title class="d-flex align-center">
              <span>Samba Groups</span>
              <v-spacer></v-spacer>
              <v-btn color="primary" prepend-icon="mdi-account-group" @click="openAddGroupDialog">
                Add Group
              </v-btn>
            </v-card-title>
            <v-card-text>
              <v-text-field
                v-model="groupSearch"
                prepend-icon="mdi-magnify"
                label="Search"
                single-line
                hide-details
                class="mb-4"
              ></v-text-field>
              <v-data-table
                :headers="groupHeaders"
                :items="groups"
                :search="groupSearch"
                class="elevation-1"
                fixed-header
                height="300px"
                hide-default-footer
                density="compact"
                item-value="name"
              >
                <template v-slot:item.members="{ item }">
                  {{ item.member_usernames && item.member_usernames.length > 0 
                    ? item.member_usernames.join(', ') 
                    : '-' }}
                </template>
                <template v-slot:item.actions="{ item }">
                  <v-btn icon variant="text" size="small" @click="openEditGroupDialog(item)">
                    <v-icon>mdi-pencil</v-icon>
                  </v-btn>
                  <v-btn icon variant="text" size="small" color="error" @click="openDeleteGroupDialog(item)">
                    <v-icon>mdi-delete</v-icon>
                  </v-btn>
                </template>
                <template v-slot:no-data>
                  <div class="text-center">No groups found</div>
                </template>
              </v-data-table>
            </v-card-text>
          </v-card>

          <!-- Add Group Dialog -->
          <v-dialog v-model="addGroupDialog" max-width="500px">
            <v-card>
              <v-card-title>Add Group</v-card-title>
              <v-card-text>
                <v-form ref="addGroupForm" v-model="addGroupFormValid">
                  <v-text-field
                    v-model="editedGroup.name"
                    label="Group Name"
                    required
                    :rules="[v => !!v || 'Group name is required']"
                  ></v-text-field>
                  <v-text-field
                    v-model="editedGroup.description"
                    label="Description"
                  ></v-text-field>
                  <v-select
                    v-model="editedGroup.members"
                    :items="users"
                    item-title="username"
                    item-value="id"
                    label="Group Members"
                    multiple
                    chips
                    clearable
                  ></v-select>
                </v-form>
              </v-card-text>
              <v-card-actions>
                <v-spacer></v-spacer>
                <v-btn color="blue-darken-1" variant="text" @click="closeGroupDialog">Cancel</v-btn>
                <v-btn color="blue-darken-1" variant="text" @click="saveGroup" :disabled="!addGroupFormValid">Save</v-btn>
              </v-card-actions>
            </v-card>
          </v-dialog>

          <!-- Edit Group Dialog -->
          <v-dialog v-model="editGroupDialog" max-width="500px">
            <v-card>
              <v-card-title>Edit Group</v-card-title>
              <v-card-text>
                <v-form ref="editGroupForm" v-model="editGroupFormValid">
                  <v-text-field
                    v-model="editedGroup.name"
                    label="Group Name"
                    disabled
                  ></v-text-field>
                  <v-text-field
                    v-model="editedGroup.description"
                    label="Description"
                  ></v-text-field>
                  <v-select
                    v-model="editedGroup.members"
                    :items="users"
                    item-title="username"
                    item-value="id"
                    label="Group Members"
                    multiple
                    chips
                    clearable
                  ></v-select>
                </v-form>
              </v-card-text>
              <v-card-actions>
                <v-spacer></v-spacer>
                <v-btn color="blue-darken-1" variant="text" @click="closeGroupDialog">Cancel</v-btn>
                <v-btn color="blue-darken-1" variant="text" @click="saveGroup" :disabled="!editGroupFormValid">Save</v-btn>
              </v-card-actions>
            </v-card>
          </v-dialog>

          <!-- Delete Group Dialog -->
          <v-dialog v-model="deleteGroupDialog" max-width="500px">
            <v-card>
              <v-card-title>Delete Group</v-card-title>
              <v-card-text>
                Are you sure you want to delete the group "{{ editedGroup.name }}"?
                This action cannot be undone.
              </v-card-text>
              <v-card-actions>
                <v-spacer></v-spacer>
                <v-btn color="blue-darken-1" variant="text" @click="closeGroupDialog">Cancel</v-btn>
                <v-btn color="red-darken-1" variant="text" @click="deleteGroup">Delete</v-btn>
              </v-card-actions>
            </v-card>
          </v-dialog>
        </v-window-item>

        <!-- Shares Tab -->
        <v-window-item value="shares">
          <v-card>
            <v-card-title class="d-flex align-center">
              <span>Samba Shares</span>
              <v-spacer></v-spacer>
              <v-btn color="primary" prepend-icon="mdi-folder-plus" @click="openAddShareDialog">
                Add Share
              </v-btn>
            </v-card-title>
            <v-card-text>
              <v-text-field
                v-model="shareSearch"
                prepend-icon="mdi-magnify"
                label="Search"
                single-line
                hide-details
                class="mb-4"
              ></v-text-field>
              <v-data-table
                :headers="shareHeaders"
                :items="shares"
                :search="shareSearch"
                class="elevation-1"
                fixed-header
                height="300px"
                hide-default-footer
                density="compact"
                item-value="path"
              >
                <template v-slot:item.is_public="{ item }">
                  {{ item.is_public ? 'Yes' : 'No' }}
                </template>
                <template v-slot:item.actions="{ item }">
                  <v-btn icon variant="text" size="small" @click="openEditShareDialog(item)">
                    <v-icon>mdi-pencil</v-icon>
                  </v-btn>
                  <v-btn icon variant="text" size="small" color="error" @click="openDeleteShareDialog(item)">
                    <v-icon>mdi-delete</v-icon>
                  </v-btn>
                </template>
                <template v-slot:no-data>
                  <div class="text-center">No shares found</div>
                </template>
              </v-data-table>
            </v-card-text>
          </v-card>

          <!-- Add Share Dialog -->
          <v-dialog v-model="addShareDialog" max-width="500px">
            <v-card>
              <v-card-title>Add Share</v-card-title>
              <v-card-text>
                <v-form ref="addShareForm" v-model="addShareFormValid">
                  <v-text-field
                    v-model="editedShare.name"
                    label="Share Name"
                    required
                    :rules="[v => !!v || 'Share name is required']"
                  ></v-text-field>
                  <v-text-field
                    v-model="editedShare.path"
                    label="Path"
                    required
                    :rules="[v => !!v || 'Path is required']"
                  ></v-text-field>
                  <v-text-field
                    v-model="editedShare.description"
                    label="Description"
                  ></v-text-field>
                  <v-select
                    v-model="editedShare.default_permission"
                    :items="permissionOptions"
                    label="Permission"
                    required
                  ></v-select>
                  <v-switch
                    v-model="editedShare.is_public"
                    label="Public"
                    color="primary"
                  ></v-switch>

                  <template v-if="!editedShare.is_public">
                    <v-select
                      v-model="editedShare.allowed_users"
                      :items="users"
                      item-title="username"
                      item-value="id"
                      label="Allowed Users"
                      multiple
                      chips
                      clearable
                    ></v-select>

                    <v-select
                      v-model="editedShare.allowed_groups"
                      :items="groups"
                      item-title="name"
                      item-value="id"
                      label="Allowed Groups"
                      multiple
                      chips
                      clearable
                    ></v-select>
                  </template>
                </v-form>
              </v-card-text>
              <v-card-actions>
                <v-spacer></v-spacer>
                <v-btn color="blue-darken-1" variant="text" @click="closeShareDialog">Cancel</v-btn>
                <v-btn color="blue-darken-1" variant="text" @click="saveShare" :disabled="!addShareFormValid">Save</v-btn>
              </v-card-actions>
            </v-card>
          </v-dialog>

          <!-- Edit Share Dialog -->
          <v-dialog v-model="editShareDialog" max-width="500px">
            <v-card>
              <v-card-title>Edit Share</v-card-title>
              <v-card-text>
                <v-form ref="editShareForm" v-model="editShareFormValid">
                  <v-text-field
                    v-model="editedShare.name"
                    label="Share Name"
                    disabled
                  ></v-text-field>
                  <v-text-field
                    v-model="editedShare.path"
                    label="Path"
                    disabled
                  ></v-text-field>
                  <v-text-field
                    v-model="editedShare.description"
                    label="Description"
                  ></v-text-field>
                  <v-select
                    v-model="editedShare.default_permission"
                    :items="permissionOptions"
                    label="Permission"
                    required
                  ></v-select>
                  <v-switch
                    v-model="editedShare.is_public"
                    label="Public"
                    color="primary"
                  ></v-switch>

                  <template v-if="!editedShare.is_public">
                    <v-select
                      v-model="editedShare.allowed_users"
                      :items="users"
                      item-title="username"
                      item-value="id"
                      label="Allowed Users"
                      multiple
                      chips
                      clearable
                    ></v-select>

                    <v-select
                      v-model="editedShare.allowed_groups"
                      :items="groups"
                      item-title="name"
                      item-value="id"
                      label="Allowed Groups"
                      multiple
                      chips
                      clearable
                    ></v-select>
                  </template>
                </v-form>
              </v-card-text>
              <v-card-actions>
                <v-spacer></v-spacer>
                <v-btn color="blue-darken-1" variant="text" @click="closeShareDialog">Cancel</v-btn>
                <v-btn color="blue-darken-1" variant="text" @click="saveShare" :disabled="!editShareFormValid">Save</v-btn>
              </v-card-actions>
            </v-card>
          </v-dialog>

          <!-- Delete Share Dialog -->
          <v-dialog v-model="deleteShareDialog" max-width="500px">
            <v-card>
              <v-card-title>Delete Share</v-card-title>
              <v-card-text>
                Are you sure you want to delete the share "{{ editedShare.name }}" ({{ editedShare.path }})?
                This action cannot be undone.
              </v-card-text>
              <v-card-actions>
                <v-spacer></v-spacer>
                <v-btn color="blue-darken-1" variant="text" @click="closeShareDialog">Cancel</v-btn>
                <v-btn color="red-darken-1" variant="text" @click="deleteShare">Delete</v-btn>
              </v-card-actions>
            </v-card>
          </v-dialog>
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
const shares = ref([]);
const connectedSessions = ref([]);
const logs = ref([]);

// UI state
const activeTab = ref('overview');
const logService = ref('smbd');
const logLines = ref(100);

// Users Tab data
const userHeaders = [
  { title: 'Username', key: 'username' },
  { title: 'Full Name', key: 'full_name', format: value => value || '-' },
  { title: 'Description', key: 'description', format: value => value || '-' },
  { title: 'Actions', key: 'actions', sortable: false }
];
const userSearch = ref('');
const addUserDialog = ref(false);
const editUserDialog = ref(false);
const deleteUserDialog = ref(false);
const addUserFormValid = ref(false);
const editUserFormValid = ref(true);
const editedUser = ref({
  username: '',
  password: '',
  full_name: '',
  description: ''
});
const defaultUser = {
  username: '',
  password: '',
  full_name: '',
  description: ''
};

// Groups Tab data
const groupHeaders = [
  { title: 'Name', key: 'name' },
  { title: 'Description', key: 'description', format: value => value || '-' },
  { title: 'Members', key: 'members' },
  { title: 'Actions', key: 'actions', sortable: false }
];
const groupSearch = ref('');
const addGroupDialog = ref(false);
const editGroupDialog = ref(false);
const deleteGroupDialog = ref(false);
const addGroupFormValid = ref(false);
const editGroupFormValid = ref(true);
const editedGroup = ref({
  name: '',
  description: '',
  members: []
});
const defaultGroup = {
  name: '',
  description: '',
  members: []
};

// Shares Tab data
const shareHeaders = [
  { title: 'Name', key: 'name' },
  { title: 'Path', key: 'path' },
  { title: 'Permission', key: 'default_permission' },
  { title: 'Public', key: 'is_public' },
  { title: 'Actions', key: 'actions', sortable: false }
];
const shareSearch = ref('');
const addShareDialog = ref(false);
const editShareDialog = ref(false);
const deleteShareDialog = ref(false);
const addShareFormValid = ref(false);
const editShareFormValid = ref(true);
const editedShare = ref({
  name: '',
  path: '',
  description: '',
  default_permission: 'read_only',
  is_public: false,
  allowed_users: [],
  allowed_groups: []
});
const defaultShare = {
  name: '',
  path: '',
  description: '',
  default_permission: 'read_only',
  is_public: false,
  allowed_users: [],
  allowed_groups: []
};
const permissionOptions = [
  { title: 'Read Only', value: 'read_only' },
  { title: 'Read Write', value: 'read_write' },
  { title: 'Full Access', value: 'full_access' }
];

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

// Fetch shares
const fetchShares = async () => {
  try {
    shares.value = await $api.sambaService.getShares(serverId.value);
  } catch (err) {
    console.error('Error fetching shares:', err);
    error.value = 'Failed to load shares.';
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
      fetchShares(),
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

// Users Tab methods
const openAddUserDialog = () => {
  editedUser.value = { ...defaultUser };
  addUserDialog.value = true;
};

const openEditUserDialog = (item) => {
  // Handle both possible ways of accessing item data in v-data-table
  const userData = item.raw || item;
  editedUser.value = { ...userData, password: '' };
  editUserDialog.value = true;
};

const openDeleteUserDialog = (item) => {
  // Handle both possible ways of accessing item data in v-data-table
  const userData = item.raw || item;
  editedUser.value = { ...userData };
  deleteUserDialog.value = true;
};

const closeUserDialog = () => {
  addUserDialog.value = false;
  editUserDialog.value = false;
  deleteUserDialog.value = false;
  // Wait for dialog to close before resetting form
  setTimeout(() => {
    editedUser.value = { ...defaultUser };
  }, 300);
};

const saveUser = async () => {
  try {
    if (addUserDialog.value) {
      // Create new user
      await $api.sambaService.createUser(serverId.value, editedUser.value);
      closeUserDialog();
      await fetchUsers();
    } else if (editUserDialog.value) {
      // Update existing user
      const userData = { ...editedUser.value };
      // If password is empty, remove it from the request
      if (!userData.password) {
        delete userData.password;
      }
      await $api.sambaService.updateUser(serverId.value, userData.username, userData);
      closeUserDialog();
      await fetchUsers();
    }
  } catch (err) {
    console.error('Error saving user:', err);
    error.value = 'Failed to save user.';
  }
};

const deleteUser = async () => {
  try {
    await $api.sambaService.deleteUser(serverId.value, editedUser.value.username);
    closeUserDialog();
    await fetchUsers();
  } catch (err) {
    console.error('Error deleting user:', err);
    error.value = 'Failed to delete user.';
  }
};

// Groups Tab methods
const openAddGroupDialog = () => {
  editedGroup.value = { ...defaultGroup };
  addGroupDialog.value = true;
};

const openEditGroupDialog = (item) => {
  // Handle both possible ways of accessing item data in v-data-table
  const groupData = item.raw || item;
  editedGroup.value = { ...groupData };
  editGroupDialog.value = true;
};

const openDeleteGroupDialog = (item) => {
  // Handle both possible ways of accessing item data in v-data-table
  const groupData = item.raw || item;
  editedGroup.value = { ...groupData };
  deleteGroupDialog.value = true;
};

const closeGroupDialog = () => {
  addGroupDialog.value = false;
  editGroupDialog.value = false;
  deleteGroupDialog.value = false;
  // Wait for dialog to close before resetting form
  setTimeout(() => {
    editedGroup.value = { ...defaultGroup };
  }, 300);
};

const saveGroup = async () => {
  try {
    if (addGroupDialog.value) {
      // Create new group
      await $api.sambaService.createGroup(serverId.value, editedGroup.value);
      closeGroupDialog();
      await fetchGroups();
    } else if (editGroupDialog.value) {
      // Update existing group
      const groupData = { ...editedGroup.value };
      await $api.sambaService.updateGroup(serverId.value, groupData.name, groupData);
      closeGroupDialog();
      await fetchGroups();
    }
  } catch (err) {
    console.error('Error saving group:', err);
    error.value = 'Failed to save group.';
  }
};

const deleteGroup = async () => {
  try {
    await $api.sambaService.deleteGroup(serverId.value, editedGroup.value.name);
    closeGroupDialog();
    await fetchGroups();
  } catch (err) {
    console.error('Error deleting group:', err);
    error.value = 'Failed to delete group.';
  }
};

// Shares Tab methods
const openAddShareDialog = () => {
  editedShare.value = { ...defaultShare };
  addShareDialog.value = true;
};

const openEditShareDialog = (item) => {
  // Handle both possible ways of accessing item data in v-data-table
  const shareData = item.raw || item;
  editedShare.value = { ...shareData };
  editShareDialog.value = true;
};

const openDeleteShareDialog = (item) => {
  // Handle both possible ways of accessing item data in v-data-table
  const shareData = item.raw || item;
  editedShare.value = { ...shareData };
  deleteShareDialog.value = true;
};

const closeShareDialog = () => {
  addShareDialog.value = false;
  editShareDialog.value = false;
  deleteShareDialog.value = false;
  // Wait for dialog to close before resetting form
  setTimeout(() => {
    editedShare.value = { ...defaultShare };
  }, 300);
};

const saveShare = async () => {
  try {
    if (addShareDialog.value) {
      // Create new share
      await $api.sambaService.createShare(serverId.value, editedShare.value);
      closeShareDialog();
      await fetchShares();
    } else if (editShareDialog.value) {
      // Update existing share
      const shareData = { ...editedShare.value };
      await $api.sambaService.updateShare(serverId.value, shareData.path, shareData);
      closeShareDialog();
      await fetchShares();
    }
  } catch (err) {
    console.error('Error saving share:', err);
    error.value = 'Failed to save share.';
  }
};

const deleteShare = async () => {
  try {
    await $api.sambaService.deleteShare(serverId.value, editedShare.value.path);
    closeShareDialog();
    await fetchShares();
  } catch (err) {
    console.error('Error deleting share:', err);
    error.value = 'Failed to delete share.';
  }
};

// Redirect to login if not logged in and load data
onMounted(() => {
  if (!isLoggedIn.value) {
    navigateTo('/login');
  } else {
    refreshData();
  }
});
</script>

<style scoped>
/* :deep() нужен, чтобы правило прошло сквозь v-table shadow-DOM-подобную структуру */
:deep(.v-table tbody tr:nth-child(odd)) {
  background: rgba(var(--v-theme-on-surface), .04);  /* выберите любую палитру */
}
</style>
