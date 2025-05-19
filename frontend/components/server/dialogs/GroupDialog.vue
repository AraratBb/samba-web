<template>
  <v-dialog v-model="dialog" max-width="500px">
    <v-card>
      <v-card-title>{{ mode === 'add' ? 'Добавить группу' : 'Редактировать группу' }}</v-card-title>
      <v-card-text>
        <v-form ref="form" v-model="formValid">
          <v-text-field
            v-model="groupData.name"
            label="Название группы"
            :disabled="mode === 'edit'"
            :rules="mode === 'add' ? [v => !!v || 'Название группы обязательно'] : []"
          />
          <v-text-field v-model="groupData.description" label="Описание" />
          <v-select
            v-model="groupData.members"
            :items="users"
            item-title="username"
            item-value="id"
            label="Участники группы"
            multiple
            chips
            clearable
          />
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
    group: {
      type: Object,
      default: () => ({
        name: '',
        description: '',
        members: []
      })
    },
    users: {
      type: Array,
      default: () => []
    }
  })

  const emit = defineEmits(['update:modelValue', 'save', 'close'])

  const dialog = computed({
    get: () => props.modelValue,
    set: value => emit('update:modelValue', value)
  })

  const groupData = ref({ ...props.group })
  const formValid = ref(false)
  const form = ref(null)

  // Watch for changes in the group prop
  watch(
    () => props.group,
    newGroup => {
      groupData.value = { ...newGroup }
    },
    { deep: true }
  )

  // Watch for dialog open/close
  watch(dialog, newValue => {
    if (!newValue) {
      emit('close')
    }
  })

  // Save group data
  const save = () => {
    emit('save', { ...groupData.value })
  }
</script>
