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
        allowed_groups: []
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
    permissionOptions: {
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

  // Save share data
  const save = () => {
    emit('save', { ...shareData.value })
  }
</script>
