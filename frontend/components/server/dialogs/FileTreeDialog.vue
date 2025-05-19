<template>
  <v-dialog v-model="dialog" max-width="800px">
    <v-card>
      <v-card-title>Дерево файлов: {{ share.name }}</v-card-title>
      <v-card-text>
        <v-alert v-if="loading" type="info" text="Загрузка дерева файлов..."></v-alert>
        <v-alert v-if="error" type="error" :text="error"></v-alert>

        <div v-if="!loading && !error" class="file-tree">
          <pre>{{ fileTree }}</pre>
        </div>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn color="primary" variant="text" @click="$emit('close')">Закрыть</v-btn>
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
  share: {
    type: Object,
    default: () => ({
      name: '',
      path: ''
    })
  },
  fileTree: {
    type: String,
    default: ''
  },
  loading: {
    type: Boolean,
    default: false
  },
  error: {
    type: String,
    default: ''
  }
})

const emit = defineEmits(['update:modelValue', 'close'])

const dialog = computed({
  get: () => props.modelValue,
  set: value => emit('update:modelValue', value)
})

// Watch for dialog open/close
watch(dialog, newValue => {
  if (!newValue) {
    emit('close')
  }
})
</script>

<style scoped>
.file-tree {
  max-height: 500px;
  overflow-y: auto;
  background-color: #f5f5f5;
  padding: 16px;
  border-radius: 4px;
  font-family: monospace;
  white-space: pre;
}
</style>
