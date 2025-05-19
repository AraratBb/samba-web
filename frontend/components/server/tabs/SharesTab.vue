<template>
  <v-card>
    <v-card-title class="d-flex align-center">
      <span>Ресурсы Samba</span>
      <v-spacer />
      <v-btn color="primary" prepend-icon="mdi-folder-plus" @click="openAddShareDialog">
        Добавить ресурс
      </v-btn>
    </v-card-title>
    <v-card-text>
      <SearchField v-model="shareSearch" />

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
        <template #item.is_public="{ item }">
          {{ item.is_public ? 'Да' : 'Нет' }}
        </template>
        <template #item.default_permission="{ item }">
          {{ getPermissionTitle(item.default_permission) }}
        </template>
        <template #item.actions="{ item }">
          <v-btn icon variant="text" size="small" title="Редактировать ресурс" @click="openEditShareDialog(item)">
            <v-icon>mdi-pencil</v-icon>
          </v-btn>
          <v-btn icon variant="text" size="small" title="Просмотр файлов" @click="openFileTreeDialog(item)">
            <v-icon>mdi-file-tree</v-icon>
          </v-btn>
          <v-btn icon variant="text" size="small" title="Скачать архив" @click="downloadShareZip(item)">
            <v-icon>mdi-download</v-icon>
          </v-btn>
          <v-btn
            icon
            variant="text"
            size="small"
            color="error"
            title="Удалить ресурс"
            @click="openDeleteShareDialog(item)"
          >
            <v-icon>mdi-delete</v-icon>
          </v-btn>
        </template>
        <template #no-data>
          <div class="text-center">Ресурсы не найдены</div>
        </template>
      </v-data-table>
    </v-card-text>
  </v-card>

  <!-- Share Dialog for Add/Edit -->
  <ShareDialog
    v-model="shareDialog"
    :mode="dialogMode"
    :share="editedShare"
    :users="users"
    :groups="groups"
    :permission-options="permissionOptions"
    @save="saveShare"
    @close="closeShareDialog"
  />

  <!-- Confirm Dialog for Delete -->
  <ConfirmDialog
    v-model="deleteShareDialog"
    title="Удалить ресурс"
    :message="`Вы уверены, что хотите удалить ресурс '${editedShare.name}' (${editedShare.path})? Это действие нельзя отменить.`"
    @confirm="deleteShare"
    @cancel="closeShareDialog"
  />

  <!-- File Tree Dialog -->
  <FileTreeDialog
    v-model="fileTreeDialog"
    :share="editedShare"
    :file-tree="fileTree"
    :loading="fileTreeLoading"
    :error="fileTreeError"
    @close="closeFileTreeDialog"
  />
</template>

<script setup>
  import { ref, defineProps, defineEmits, computed } from 'vue'

  import { useNuxtApp } from '#app'
  import ConfirmDialog from '~/components/common/ConfirmDialog.vue'
  import SearchField from '~/components/common/SearchField.vue'
  import FileTreeDialog from '~/components/server/dialogs/FileTreeDialog.vue'
  import ShareDialog from '~/components/server/dialogs/ShareDialog.vue'
  import { useShares } from '~/composables/useShares'

  const props = defineProps({
    serverId: {
      type: String,
      required: true
    },
    shares: {
      type: Array,
      required: true
    },
    users: {
      type: Array,
      required: true
    },
    groups: {
      type: Array,
      required: true
    }
  })

  const emit = defineEmits(['refresh'])

  // Get API from Nuxt app
  const { $api } = useNuxtApp()

  // Get share methods from composable
  const {
    createShare,
    updateShare,
    deleteShare: removeShare
  } = useShares(
    $api,
    computed(() => props.serverId)
  )

  // UI state
  const shareSearch = ref('')
  const shareDialog = ref(false)
  const deleteShareDialog = ref(false)
  const fileTreeDialog = ref(false)
  const dialogMode = ref('add')
  const editedShare = ref({
    name: '',
    path: '',
    description: '',
    default_permission: 'read_only',
    is_public: false,
    allowed_users: [],
    allowed_groups: []
  })

  // File tree state
  const fileTree = ref('')
  const fileTreeLoading = ref(false)
  const fileTreeError = ref('')

  // Table headers
  const shareHeaders = [
    { title: 'Название', key: 'name' },
    { title: 'Путь', key: 'path' },
    { title: 'Права доступа', key: 'default_permission' },
    { title: 'Публичный', key: 'is_public' },
    { title: 'Действия', key: 'actions', sortable: false }
  ]

  // Permission options
  const permissionOptions = [
    { title: 'Только чтение', value: 'RO' },
    { title: 'Чтение и запись', value: 'RW' },
    { title: 'Полный доступ', value: 'FA' }
  ]

  // Dialog methods
  const openAddShareDialog = () => {
    editedShare.value = {
      name: '',
      path: '',
      description: '',
      default_permission: 'RO',
      is_public: false,
      allowed_users: [],
      allowed_groups: []
    }
    dialogMode.value = 'add'
    shareDialog.value = true
  }

  const openEditShareDialog = item => {
    const shareData = item.raw || item
    editedShare.value = { ...shareData }
    dialogMode.value = 'edit'
    shareDialog.value = true
  }

  const openDeleteShareDialog = item => {
    const shareData = item.raw || item
    editedShare.value = { ...shareData }
    deleteShareDialog.value = true
  }

  const closeShareDialog = () => {
    shareDialog.value = false
    deleteShareDialog.value = false
  }

  const openFileTreeDialog = item => {
    const shareData = item.raw || item
    editedShare.value = { ...shareData }
    fileTree.value = ''
    fileTreeError.value = ''
    fileTreeLoading.value = true
    fileTreeDialog.value = true

    // Fetch the file tree from the API
    $api.sambaService.getFileTree(props.serverId, shareData.id)
      .then(response => {
        fileTree.value = response.file_tree
        fileTreeLoading.value = false
      })
      .catch(error => {
        console.error('Error fetching file tree:', error)
        fileTreeError.value = error || 'Failed to load file tree'
        fileTreeLoading.value = false
      })
  }

  const closeFileTreeDialog = () => {
    fileTreeDialog.value = false
  }

  const downloadShareZip = item => {
    const shareData = item.raw || item
    // Call the API service method to download the zip
    $api.sambaService.downloadShareZip(props.serverId, shareData.id)
  }

  // Data methods
  const saveShare = async shareData => {
    let success = false

    if (dialogMode.value === 'add') {
      success = await createShare(shareData)
    } else {
      success = await updateShare(shareData.path, shareData)
    }

    if (success) {
      closeShareDialog()
      emit('refresh')
    }
  }

  const deleteShare = async () => {
    const success = await removeShare(editedShare.value.path)
    if (success) {
      closeShareDialog()
      emit('refresh')
    }
  }

  // Helper function to get human-readable permission title
  const getPermissionTitle = (permissionValue) => {
    const permission = permissionOptions.find(option => option.value === permissionValue)
    return permission ? permission.title : permissionValue
  }
</script>
