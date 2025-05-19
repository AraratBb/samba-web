<template>
  <v-dialog v-model="dialog" max-width="500px">
    <v-card>
      <v-card-title>{{ title }}</v-card-title>
      <v-card-text>
        {{ message }}
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn color="blue-darken-1" variant="text" @click="handleCancel"> Отмена </v-btn>
        <v-btn color="red-darken-1" variant="text" @click="handleConfirm">
          {{ confirmButtonText }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup>
  import { computed, watch } from 'vue'

  const props = defineProps({
    modelValue: {
      type: Boolean,
      default: false
    },
    title: {
      type: String,
      default: 'Подтвердить'
    },
    message: {
      type: String,
      default: 'Вы уверены, что хотите продолжить? Это действие нельзя отменить.'
    },
    confirmButtonText: {
      type: String,
      default: 'Удалить'
    }
  })

  const emit = defineEmits(['update:modelValue', 'confirm', 'cancel'])

  const dialog = computed({
    get: () => props.modelValue,
    set: value => emit('update:modelValue', value)
  })

  // Close dialog when cancel is clicked
  const handleCancel = () => {
    dialog.value = false
    emit('cancel')
  }

  // Close dialog when confirm is clicked
  const handleConfirm = () => {
    dialog.value = false
    emit('confirm')
  }

  // Watch for dialog close and emit cancel
  watch(dialog, newValue => {
    if (!newValue) {
      emit('cancel')
    }
  })
</script>
