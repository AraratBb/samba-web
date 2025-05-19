<template>
  <v-container>
    <v-row justify="center">
      <v-col cols="12" md="10">
        <v-card class="mt-5">
          <v-card-title class="text-h4 d-flex align-center">
            <span>Подключения к серверам</span>
            <v-spacer />
            <v-btn color="primary" prepend-icon="mdi-plus" @click="showAddDialog = true">
              Добавить сервер
            </v-btn>
          </v-card-title>

          <v-card-text>
            <v-alert v-if="error" type="error" class="mb-4">
              {{ error }}
            </v-alert>

            <div v-if="loading" class="d-flex justify-center my-5">
              <v-progress-circular indeterminate color="primary" />
            </div>

            <div v-else-if="serverConnections.length === 0" class="text-center my-5">
              <p class="text-h6 text-grey">Подключения к серверам не найдены</p>
              <p class="text-body-1 text-grey-darken-1">
                Нажмите кнопку "Добавить сервер", чтобы создать ваше первое подключение к серверу.
              </p>
            </div>

            <div v-else>
              <SearchField v-model="serverSearch" />

              <v-data-table
                :headers="serverHeaders"
                :items="serverConnections"
                :search="serverSearch"
                class="elevation-0"
                fixed-header
                hide-default-footer
                height="400px"
                density="compact"
                item-value="id"
              >
                <template #item.use_ssh_key="{ item }">
                  {{ item.use_ssh_key ? 'SSH-ключ' : 'Пароль' }}
                </template>
                <template #item.updated_at="{ item }">
                  {{ new Date(item.updated_at).toLocaleString() }}
                </template>
                <template #item.actions="{ item }">
                  <v-btn variant="text" color="primary" size="small" :to="`/server/${item.id}`">
                    Управление
                  </v-btn>
                  <v-btn icon variant="text" size="small" @click="editConnection(item)">
                    <v-icon>mdi-pencil</v-icon>
                  </v-btn>
                  <v-btn
                    icon
                    variant="text"
                    size="small"
                    color="error"
                    @click="confirmDelete(item)"
                  >
                    <v-icon>mdi-delete</v-icon>
                  </v-btn>
                </template>
                <template #no-data>
                  <div class="text-center">Подключения к серверам не найдены</div>
                </template>
              </v-data-table>
            </div>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Add/Edit Server Connection Dialog -->
    <v-dialog v-model="showAddDialog" max-width="600px">
      <v-card>
        <v-card-title>
          {{
            editMode ? 'Редактировать подключение к серверу' : 'Добавить подключение к серверу'
          }}
        </v-card-title>
        <v-card-text>
          <v-alert v-if="error" type="error" class="mb-4" dismissible @click:close="error = null">
            {{ error }}
          </v-alert>

          <v-form ref="form" @submit.prevent="saveConnection">
            <v-text-field
              v-model="connectionForm.name"
              label="Название подключения"
              required
              :rules="[v => !!v || 'Название обязательно']"
            />

            <v-text-field
              v-model="connectionForm.host"
              label="Хост (имя хоста или IP-адрес)"
              required
              hint="Пример: example.com или 192.168.1.1"
              :rules="[v => !!v || 'Хост обязателен']"
            />

            <v-text-field
              v-model="connectionForm.username"
              label="Имя пользователя"
              required
              :rules="[v => !!v || 'Имя пользователя обязательно']"
            />

            <v-checkbox v-model="connectionForm.use_ssh_key" label="Использовать аутентификацию по SSH-ключу" />

            <v-text-field
              v-if="!connectionForm.use_ssh_key"
              v-model="connectionForm.password"
              label="Пароль"
              type="password"
              :required="!connectionForm.use_ssh_key"
              :rules="[v => !connectionForm.use_ssh_key || !!v || 'Пароль обязателен']"
            />

            <v-textarea
              v-if="connectionForm.use_ssh_key"
              v-model="connectionForm.ssh_key"
              label="Приватный SSH-ключ"
              :required="connectionForm.use_ssh_key"
              rows="5"
              :rules="[v => !connectionForm.use_ssh_key || !!v || 'SSH-ключ обязателен']"
            />
          </v-form>
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn color="grey" variant="text" @click="closeAddDialog"> Отмена </v-btn>
          <v-btn color="primary" :loading="saving" @click="saveConnection"> Сохранить </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <!-- Delete Confirmation Dialog -->
    <v-dialog v-model="showDeleteDialog" max-width="400px">
      <v-card v-if="connectionToDelete">
        <v-card-title>Подтверждение удаления</v-card-title>
        <v-card-text>
          Вы уверены, что хотите удалить подключение к серверу "{{ connectionToDelete.name }}"?
          Это действие нельзя отменить.
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn color="grey" variant="text" @click="showDeleteDialog = false"> Отмена </v-btn>
          <v-btn color="error" :loading="deleting" @click="deleteConnection"> Удалить </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-container>
</template>

<script setup>
  import { ref, computed, onMounted } from 'vue'

  import { useNuxtApp } from '#app'
  import SearchField from '~/components/common/SearchField.vue'

  definePageMeta({
    layout: 'default'
  })

  const { $auth, $api } = useNuxtApp()

  // Check if user is logged in
  const isLoggedIn = computed(() => $auth.state.isLoggedIn)
  // eslint-disable-next-line no-unused-vars
  const user = computed(() => $auth.state.user)

  // Server connections data
  const serverConnections = ref([])
  const loading = ref(false)
  const error = ref(null)
  const serverSearch = ref('')

  // Table headers
  const serverHeaders = [
    { title: 'Название', key: 'name' },
    { title: 'Хост', key: 'host' },
    { title: 'Имя пользователя', key: 'username' },
    { title: 'Аутентификация', key: 'use_ssh_key' },
    { title: 'Последнее обновление', key: 'updated_at' },
    { title: 'Действия', key: 'actions', sortable: false }
  ]

  // Form data
  const showAddDialog = ref(false)
  const editMode = ref(false)
  const connectionForm = ref({
    name: '',
    host: '',
    username: '',
    password: '',
    use_ssh_key: false,
    ssh_key: ''
  })
  const saving = ref(false)

  // Delete dialog
  const showDeleteDialog = ref(false)
  const connectionToDelete = ref(null)
  const deleting = ref(false)

  // Fetch server connections
  const fetchServerConnections = async () => {
    loading.value = true
    error.value = null

    try {
      const response = await $api.serverConnection.getAll()
      console.log('API response:', response)

      // Since pagination is disabled, response should be a direct array
      if (Array.isArray(response)) {
        // Filter out any null, undefined values, or objects without an id
        serverConnections.value = response.filter(connection => connection && connection.id)
      } else {
        console.error('Unexpected response format:', response)
        serverConnections.value = []
      }
    } catch (err) {
      console.error('Error fetching server connections:', err)
      error.value = 'Не удалось загрузить подключения к серверам. Пожалуйста, попробуйте снова.'
    } finally {
      loading.value = false
    }
  }

  // Edit connection
  const editConnection = connection => {
    // Validate connection before proceeding
    if (!connection || !connection.id) {
      console.error('Cannot edit: Invalid connection or missing ID', connection)
      return
    }

    editMode.value = true
    connectionForm.value = {
      id: connection.id,
      name: connection.name || '',
      host: connection.host || '',
      username: connection.username || '',
      password: '',
      use_ssh_key: !!connection.use_ssh_key,
      ssh_key: ''
    }
    showAddDialog.value = true
  }

  // Save connection
  const saveConnection = async () => {
    // Validate form data before proceeding
    if (
      !connectionForm.value.name ||
      !connectionForm.value.host ||
      !connectionForm.value.username
    ) {
      error.value = 'Пожалуйста, заполните все обязательные поля.'
      return
    }

    saving.value = true

    try {
      if (editMode.value) {
        // Ensure we have a valid ID for updates
        const id = connectionForm.value.id
        if (!id) {
          throw new Error('Missing connection ID for update')
        }

        // Create a copy of the form data without the ID
        const formCopy = { ...connectionForm.value }
        delete formCopy.id

        // Only send password or ssh_key if they are provided
        const dataToSend = { ...formCopy }
        if (!dataToSend.password) delete dataToSend.password
        if (!dataToSend.ssh_key) delete dataToSend.ssh_key

        await $api.serverConnection.update(id, dataToSend)
      } else {
        await $api.serverConnection.create(connectionForm.value)
      }

      // Reset form and close dialog
      closeAddDialog()

      // Refresh server connections
      await fetchServerConnections()
    } catch (err) {
      console.error('Error saving server connection:', err)
      error.value = 'Не удалось сохранить подключение к серверу. Пожалуйста, попробуйте снова.'
    } finally {
      saving.value = false
    }
  }

  // Confirm delete
  const confirmDelete = connection => {
    // Only set connectionToDelete if connection is valid and has an id
    if (connection && connection.id) {
      connectionToDelete.value = connection
      showDeleteDialog.value = true
    } else {
      console.error('Attempted to delete an invalid connection:', connection)
    }
  }

  // Delete connection
  const deleteConnection = async () => {
    // Double-check that connectionToDelete is valid and has an id
    if (!connectionToDelete.value || !connectionToDelete.value.id) {
      console.error('Cannot delete: Invalid connection or missing ID')
      showDeleteDialog.value = false
      connectionToDelete.value = null
      return
    }

    deleting.value = true

    try {
      await $api.serverConnection.delete(connectionToDelete.value.id)
      showDeleteDialog.value = false
      connectionToDelete.value = null

      // Refresh server connections
      await fetchServerConnections()
    } catch (err) {
      console.error('Error deleting server connection:', err)
      error.value = 'Не удалось удалить подключение к серверу. Пожалуйста, попробуйте снова.'
    } finally {
      deleting.value = false
    }
  }

  // Close add dialog and reset form
  const closeAddDialog = () => {
    showAddDialog.value = false
    editMode.value = false
    error.value = null
    connectionForm.value = {
      name: '',
      host: '',
      username: '',
      password: '',
      use_ssh_key: false,
      ssh_key: ''
    }
  }

  // Redirect to login if not logged in and fetch server connections
  onMounted(() => {
    if (!isLoggedIn.value) {
      navigateTo('/login')
    } else {
      fetchServerConnections()
    }
  })

  // eslint-disable-next-line no-unused-vars
  const logout = async () => {
    try {
      // Call the logout method from the auth plugin
      await $auth.logout()
      // Navigate to the login page
      navigateTo('/login')
    } catch (error) {
      console.error('Logout error:', error)
    }
  }
</script>
