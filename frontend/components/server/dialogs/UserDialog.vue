<template>
  <v-dialog v-model="dialog" max-width="500px">
    <v-card>
      <v-card-title>{{ mode === 'add' ? 'Добавить пользователя' : 'Редактировать пользователя' }}</v-card-title>
      <v-card-text>
        <v-form ref="form" v-model="formValid">
          <v-text-field
            v-model="userData.username"
            label="Имя пользователя"
            :disabled="mode === 'edit'"
            :rules="mode === 'add' ? [v => !!v || 'Имя пользователя обязательно'] : []"
          />
          <v-text-field
            v-model="userData.password"
            label="Пароль"
            type="password"
            :rules="mode === 'add' ? [v => !!v || 'Пароль обязателен'] : []"
            :placeholder="mode === 'edit' ? 'Оставьте пустым, чтобы сохранить текущий пароль' : ''"
          />
          <v-text-field v-model="userData.full_name" label="Полное имя" />
          <v-text-field v-model="userData.description" label="Описание" />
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
    user: {
      type: Object,
      default: () => ({
        username: '',
        password: '',
        full_name: '',
        description: ''
      })
    }
  })

  const emit = defineEmits(['update:modelValue', 'save', 'close'])

  const dialog = computed({
    get: () => props.modelValue,
    set: value => emit('update:modelValue', value)
  })

  const userData = ref({ ...props.user })
  const formValid = ref(false)
  const form = ref(null)

  // Watch for changes in the user prop
  watch(
    () => props.user,
    newUser => {
      userData.value = { ...newUser }
    },
    { deep: true }
  )

  // Watch for dialog open/close
  watch(dialog, newValue => {
    if (!newValue) {
      emit('close')
    }
  })

  // Save user data
  const save = () => {
    emit('save', { ...userData.value })
  }
</script>
