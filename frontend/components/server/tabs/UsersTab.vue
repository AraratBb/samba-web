<template>
  <v-card>
    <v-card-title class="d-flex align-center">
      <span>Samba Users</span>
      <v-spacer />
      <v-btn color="primary" prepend-icon="mdi-account-plus" @click="openAddUserDialog">
        Add User
      </v-btn>
    </v-card-title>
    <v-card-text>
      <SearchField v-model="userSearch" />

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
        <template #item.actions="{ item }">
          <v-btn icon variant="text" size="small" @click="openEditUserDialog(item)">
            <v-icon>mdi-pencil</v-icon>
          </v-btn>
          <v-btn icon variant="text" size="small" color="error" @click="openDeleteUserDialog(item)">
            <v-icon>mdi-delete</v-icon>
          </v-btn>
        </template>
        <template #no-data>
          <div class="text-center">No users found</div>
        </template>
      </v-data-table>
    </v-card-text>
  </v-card>

  <!-- User Dialog for Add/Edit -->
  <UserDialog
    v-model="userDialog"
    :mode="dialogMode"
    :user="editedUser"
    @save="saveUser"
    @close="closeUserDialog"
  />

  <!-- Confirm Dialog for Delete -->
  <ConfirmDialog
    v-model="deleteUserDialog"
    title="Delete User"
    :message="`Are you sure you want to delete the user '${editedUser.username}'? This action cannot be undone.`"
    @confirm="deleteUser"
    @cancel="closeUserDialog"
  />
</template>

<script setup>
  import { ref, defineProps, defineEmits, computed } from 'vue'

  import { useNuxtApp } from '#app'
  import ConfirmDialog from '~/components/common/ConfirmDialog.vue'
  import SearchField from '~/components/common/SearchField.vue'
  import UserDialog from '~/components/server/dialogs/UserDialog.vue'
  import { useUsers } from '~/composables/useUsers'

  const props = defineProps({
    serverId: {
      type: String,
      required: true
    },
    users: {
      type: Array,
      required: true
    }
  })

  const emit = defineEmits(['refresh'])

  // Get API from Nuxt app
  const { $api } = useNuxtApp()

  // Get user methods from composable
  const {
    createUser,
    updateUser,
    deleteUser: removeUser
  } = useUsers(
    $api,
    computed(() => props.serverId)
  )

  // UI state
  const userSearch = ref('')
  const userDialog = ref(false)
  const deleteUserDialog = ref(false)
  const dialogMode = ref('add')
  const editedUser = ref({
    username: '',
    password: '',
    full_name: '',
    description: ''
  })

  // Table headers
  const userHeaders = [
    { title: 'Username', key: 'username' },
    { title: 'Full Name', key: 'full_name', format: value => value || '-' },
    { title: 'Description', key: 'description', format: value => value || '-' },
    { title: 'Actions', key: 'actions', sortable: false }
  ]

  // Dialog methods
  const openAddUserDialog = () => {
    editedUser.value = {
      username: '',
      password: '',
      full_name: '',
      description: ''
    }
    dialogMode.value = 'add'
    userDialog.value = true
  }

  const openEditUserDialog = item => {
    const userData = item.raw || item
    editedUser.value = { ...userData, password: '' }
    dialogMode.value = 'edit'
    userDialog.value = true
  }

  const openDeleteUserDialog = item => {
    const userData = item.raw || item
    editedUser.value = { ...userData }
    deleteUserDialog.value = true
  }

  const closeUserDialog = () => {
    userDialog.value = false
    deleteUserDialog.value = false
  }

  // Data methods
  const saveUser = async userData => {
    let success = false

    if (dialogMode.value === 'add') {
      success = await createUser(userData)
    } else {
      // If password is empty, remove it from the request
      if (!userData.password) {
        // eslint-disable-next-line no-unused-vars
        const { password, ...userDataWithoutPassword } = userData
        success = await updateUser(userData.username, userDataWithoutPassword)
      } else {
        success = await updateUser(userData.username, userData)
      }
    }

    if (success) {
      closeUserDialog()
      emit('refresh')
    }
  }

  const deleteUser = async () => {
    const success = await removeUser(editedUser.value.username)
    if (success) {
      closeUserDialog()
      emit('refresh')
    }
  }
</script>
