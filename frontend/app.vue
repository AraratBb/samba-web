<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
</template>

<style>
  html,
  body {
    margin: 0;
    padding: 0;
    height: 100%;
    width: 100%;
  }

  .v-data-table .v-data-table-header tr th {
    font-weight: bold !important;
  }

  /* Alternative selectors for table headers */
  .v-data-table__wrapper thead th {
    font-weight: bold !important;
  }

  .v-table thead th {
    font-weight: bold !important;
  }
</style>
