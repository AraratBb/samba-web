<template>
  <v-card>
    <v-card-title class="d-flex align-center">
      <span>Группы Samba</span>
      <v-spacer />
      <v-btn color="primary" prepend-icon="mdi-account-group" @click="openAddGroupDialog">
        Добавить группу
      </v-btn>
    </v-card-title>
    <v-card-text>
      <SearchField v-model="groupSearch" />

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
        <template #item.members="{ item }">
          {{
            item.member_usernames && item.member_usernames.length > 0
              ? item.member_usernames.join(', ')
              : '-'
          }}
        </template>
        <template #item.actions="{ item }">
          <v-btn icon variant="text" size="small" title="Редактировать группу" @click="openEditGroupDialog(item)">
            <v-icon>mdi-pencil</v-icon>
          </v-btn>
          <v-btn
            icon
            variant="text"
            size="small"
            color="error"
            title="Удалить группу"
            @click="openDeleteGroupDialog(item)"
          >
            <v-icon>mdi-delete</v-icon>
          </v-btn>
        </template>
        <template #no-data>
          <div class="text-center">Группы не найдены</div>
        </template>
      </v-data-table>
    </v-card-text>
  </v-card>

  <!-- Group Dialog for Add/Edit -->
  <GroupDialog
    v-model="groupDialog"
    :mode="dialogMode"
    :group="editedGroup"
    :users="users"
    @save="saveGroup"
    @close="closeGroupDialog"
  />

  <!-- Confirm Dialog for Delete -->
  <ConfirmDialog
    v-model="deleteGroupDialog"
    title="Удалить группу"
    :message="`Вы уверены, что хотите удалить группу '${editedGroup.name}'? Это действие нельзя отменить.`"
    @confirm="deleteGroup"
    @cancel="closeGroupDialog"
  />
</template>

<script setup>
  import { ref, defineProps, defineEmits, computed } from 'vue'

  import { useNuxtApp } from '#app'
  import ConfirmDialog from '~/components/common/ConfirmDialog.vue'
  import SearchField from '~/components/common/SearchField.vue'
  import GroupDialog from '~/components/server/dialogs/GroupDialog.vue'
  import { useGroups } from '~/composables/useGroups'

  const props = defineProps({
    serverId: {
      type: String,
      required: true
    },
    groups: {
      type: Array,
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

  // Get group methods from composable
  const {
    createGroup,
    updateGroup,
    deleteGroup: removeGroup
  } = useGroups(
    $api,
    computed(() => props.serverId)
  )

  // UI state
  const groupSearch = ref('')
  const groupDialog = ref(false)
  const deleteGroupDialog = ref(false)
  const dialogMode = ref('add')
  const editedGroup = ref({
    name: '',
    description: '',
    members: []
  })

  // Table headers
  const groupHeaders = [
    { title: 'Название', key: 'name' },
    { title: 'Описание', key: 'description', format: value => value || '-' },
    { title: 'Участники', key: 'members' },
    { title: 'Действия', key: 'actions', sortable: false }
  ]

  // Dialog methods
  const openAddGroupDialog = () => {
    editedGroup.value = {
      name: '',
      description: '',
      members: []
    }
    dialogMode.value = 'add'
    groupDialog.value = true
  }

  const openEditGroupDialog = item => {
    const groupData = item.raw || item
    editedGroup.value = { ...groupData }
    dialogMode.value = 'edit'
    groupDialog.value = true
  }

  const openDeleteGroupDialog = item => {
    const groupData = item.raw || item
    editedGroup.value = { ...groupData }
    deleteGroupDialog.value = true
  }

  const closeGroupDialog = () => {
    groupDialog.value = false
    deleteGroupDialog.value = false
  }

  // Data methods
  const saveGroup = async groupData => {
    let success = false

    if (dialogMode.value === 'add') {
      success = await createGroup(groupData)
    } else {
      success = await updateGroup(groupData.name, groupData)
    }

    if (success) {
      closeGroupDialog()
      emit('refresh')
    }
  }

  const deleteGroup = async () => {
    const success = await removeGroup(editedGroup.value.name)
    if (success) {
      closeGroupDialog()
      emit('refresh')
    }
  }
</script>
