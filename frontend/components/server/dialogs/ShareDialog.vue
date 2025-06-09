<template>
  <v-dialog v-model="dialog" max-width="500px">
    <v-card>
      <v-card-title>{{ mode === 'add' ? 'Добавить общий ресурс' : 'Редактировать общий ресурс' }}</v-card-title>
      <v-card-text>
        <v-form ref="form" v-model="formValid">
          <v-text-field
            v-model="shareData.name"
            label="Название ресурса"
            :disabled="mode === 'edit'"
            :rules="mode === 'add' ? [v => !!v || 'Название ресурса обязательно'] : []"
          />
          <v-text-field
            v-model="shareData.path"
            :disabled="mode === 'edit'"
            :rules="mode === 'add' ? [v => !!v || 'Путь обязателен'] : []"
            hint="/srv/samba/share-name"
            label="Путь"
          />
          <v-text-field v-model="shareData.description" label="Описание" />
          <v-select
            v-model="shareData.default_permission"
            :items="permissionOptions"
            label="Права доступа"
            required
            :rules="[v => !!v || 'Права доступа обязательны']"
          />
          <v-switch v-model="shareData.is_public" label="Публичный" color="primary" />

          <!-- Veto files section -->
          <v-divider class="my-4"></v-divider>
          <div class="text-subtitle-1 mb-2">Запрещенные файлы</div>

          <v-text-field
            v-model="shareData.veto_files"
            label="Шаблоны запрещенных файлов"
            hint="Например: /*.exe/*.bat/*.mp3/"
            persistent-hint
          />

          <v-switch 
            v-model="shareData.delete_veto_files" 
            label="Удалять запрещенные файлы" 
            color="primary"
            hint="Если включено, запрещенные файлы будут автоматически удаляться"
            persistent-hint
          />

          <v-divider v-if="!shareData.is_public" class="my-4"></v-divider>
          <template v-if="!shareData.is_public">
            <v-select
              v-model="shareData.allowed_users"
              :items="users"
              item-title="username"
              item-value="id"
              label="Разрешенные пользователи"
              multiple
              chips
              clearable
            />

            <v-select
              v-model="shareData.allowed_groups"
              :items="groups"
              item-title="name"
              item-value="id"
              label="Разрешенные группы"
              multiple
              chips
              clearable
            />

            <!-- Write permissions for RW mode -->
            <template v-if="shareData.default_permission === 'RW'">
              <v-divider class="my-4"></v-divider>
              <div class="text-subtitle-1 mb-2">Права на запись</div>

              <v-select
                v-model="shareData.write_allowed_users"
                :items="users"
                item-title="username"
                item-value="id"
                label="Пользователи с правами на запись"
                multiple
                chips
                clearable
              />

              <v-select
                v-model="shareData.write_allowed_groups"
                :items="groups"
                item-title="name"
                item-value="id"
                label="Группы с правами на запись"
                multiple
                chips
                clearable
              />
            </template>
          </template>
        </v-form>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn color="blue-darken-1" variant="text" @click="$emit('close')"> Отмена </v-btn>
        <v-btn color="blue-darken-1" variant="text" :disabled="!formValid" @click="save">
          Сохранить
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup>
  import { ref, computed, watch } from 'vue'

  const props = defineProps({
    modelValue: {
      type: Boolean,
      default: false
    },
    mode: {
      type: String,
      default: 'add',
      validator: value => ['add', 'edit'].includes(value)
    },
    share: {
      type: Object,
      default: () => ({
        name: '',
        path: '',
        description: '',
        default_permission: 'RO',
        is_public: false,
        allowed_users: [],
        allowed_groups: [],
        write_allowed_users: [],
        write_allowed_groups: [],
        veto_files: '',
        delete_veto_files: false
      })
    },
    users: {
      type: Array,
      default: () => []
    },
    groups: {
      type: Array,
      default: () => []
    },
    staticPermissionOptions: {
      type: Array,
      default: () => [
        { title: 'Только чтение', value: 'RO' },
        { title: 'Чтение и запись', value: 'RW' },
        { title: 'Полный доступ', value: 'FA' }
      ]
    }
  })

  const emit = defineEmits(['update:modelValue', 'save', 'close'])

  const dialog = computed({
    get: () => props.modelValue,
    set: value => emit('update:modelValue', value)
  })

  const shareData = ref({ ...props.share })
  const formValid = ref(false)
  const form = ref(null)

  // Computed property for permission options based on is_public
  const permissionOptions = computed(() => {
    if (shareData.value.is_public) {
      // For public shares, only show "FA" and "RO" options
      return [
        { title: 'Полный доступ', value: 'FA' },
        { title: 'Только чтение', value: 'RO' }
      ]
    } else {
      // For non-public shares, show all options
      return props.staticPermissionOptions
    }
  })

  // Watch for changes in the share prop
  watch(
    () => props.share,
    newShare => {
      shareData.value = { ...newShare }
    },
    { deep: true }
  )

  // Watch for dialog open/close
  watch(dialog, newValue => {
    if (!newValue) {
      emit('close')
    }
  })

  // Watch for changes in is_public to update default_permission
  watch(() => shareData.value.is_public, isPublic => {
    if (isPublic) {
      // For public shares, if current permission is not FA or RO, set it to FA
      if (!['FA', 'RO'].includes(shareData.value.default_permission)) {
        shareData.value.default_permission = 'FA'
      }
    }
  })

  // Save share data
  const save = () => {
    emit('save', { ...shareData.value })
  }
</script>
