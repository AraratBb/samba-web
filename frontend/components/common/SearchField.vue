<template>
  <v-text-field
    :model-value="modelValue"
    class="mb-4"
    density="compact"
    hide-details
    label="Search"
    prepend-icon="mdi-magnify"
    single-line
    variant="underlined"
    @update:model-value="$emit('update:modelValue', $event)"
  ></v-text-field>
</template>

<script setup>
defineProps({
  modelValue: {
    type: String,
    default: ''
  }
});

defineEmits(['update:modelValue']);
</script>