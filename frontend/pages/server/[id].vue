<template>
  <v-container>
    <v-alert v-if="error" type="error" class="mb-4">
      {{ error }}
    </v-alert>

    <div v-if="loading" class="d-flex justify-center my-5">
      <v-progress-circular indeterminate color="primary" />
    </div>

    <template v-else>
      <!-- Server Header -->
      <ServerHeader
        :server-connection="serverConnection"
        :is-service-running="isServiceRunning"
        @refresh="refreshData"
      />

      <!-- Tabs for different sections -->
      <v-tabs v-model="activeTab" bg-color="primary">
        <v-tab value="overview"> Обзор </v-tab>
        <v-tab value="users"> Пользователи </v-tab>
        <v-tab value="groups"> Группы </v-tab>
        <v-tab value="shares"> Общие папки </v-tab>
        <v-tab value="sessions"> Сессии </v-tab>
        <v-tab value="logs"> Журналы </v-tab>
      </v-tabs>

      <v-window v-model="activeTab" class="mt-4">
        <!-- Overview Tab -->
        <v-window-item value="overview">
          <OverviewTab :service-status="serviceStatus" :resource-usage="resourceUsage" />
        </v-window-item>

        <!-- Users Tab -->
        <v-window-item value="users">
          <UsersTab :server-id="serverId" :users="users" @refresh="fetchUsers" />
        </v-window-item>

        <!-- Groups Tab -->
        <v-window-item value="groups">
          <GroupsTab :server-id="serverId" :groups="groups" :users="users" @refresh="fetchGroups" />
        </v-window-item>

        <!-- Shares Tab -->
        <v-window-item value="shares">
          <SharesTab
            :server-id="serverId"
            :shares="shares"
            :users="users"
            :groups="groups"
            @refresh="fetchShares"
          />
        </v-window-item>

        <!-- Sessions Tab -->
        <v-window-item value="sessions">
          <SessionsTab :connected-sessions="connectedSessions" />
        </v-window-item>

        <!-- Logs Tab -->
        <v-window-item value="logs">
          <LogsTab :server-id="serverId" @update:logs="logs = $event" />
        </v-window-item>
      </v-window>
    </template>
  </v-container>
</template>

<script setup>
  /* eslint-disable import/order */
  import { ref, computed, onMounted, watch } from 'vue'
  import { useRoute, useRouter } from 'vue-router'
  import { useNuxtApp } from '#app'

  // Import components
  import ServerHeader from '~/components/server/ServerHeader.vue'
  import GroupsTab from '~/components/server/tabs/GroupsTab.vue'
  import LogsTab from '~/components/server/tabs/LogsTab.vue'
  import OverviewTab from '~/components/server/tabs/OverviewTab.vue'
  import SessionsTab from '~/components/server/tabs/SessionsTab.vue'
  import SharesTab from '~/components/server/tabs/SharesTab.vue'
  import UsersTab from '~/components/server/tabs/UsersTab.vue'
  // Import composables
  import { useGroups } from '~/composables/useGroups'
  import { useResourceUsage } from '~/composables/useResourceUsage'
  import { useServerConnection } from '~/composables/useServerConnection'
  import { useServiceStatus } from '~/composables/useServiceStatus'
  import { useSessions } from '~/composables/useSessions'
  import { useShares } from '~/composables/useShares'
  import { useUsers } from '~/composables/useUsers'

  definePageMeta({
    layout: 'default'
  })

  const { $auth, $api } = useNuxtApp()
  const route = useRoute()
  const router = useRouter()
  const serverId = computed(() => route.params.id)

  // Check if user is logged in
  const isLoggedIn = computed(() => $auth.state.isLoggedIn)

  // UI state
  const loading = ref(true)
  const error = ref(null)
  const activeTab = ref('overview')
  const logs = ref([])

  // Use composables
  const { serverConnection, fetchServerConnection } = useServerConnection($api, serverId)
  const { serviceStatus, isServiceRunning, fetchServiceStatus } = useServiceStatus($api, serverId)
  const { resourceUsage, fetchResourceUsage } = useResourceUsage($api, serverId)
  const { users, fetchUsers } = useUsers($api, serverId)
  const { groups, fetchGroups } = useGroups($api, serverId)
  const { shares, fetchShares } = useShares($api, serverId)
  const { connectedSessions, fetchConnectedSessions } = useSessions($api, serverId)

  // Refresh all data
  const refreshData = async () => {
    loading.value = true
    error.value = null

    try {
      await Promise.all([
        fetchServerConnection(),
        fetchServiceStatus(),
        fetchResourceUsage(),
        fetchUsers(),
        fetchGroups(),
        fetchShares(),
        fetchConnectedSessions()
      ])
    } catch (err) {
      console.error('Error refreshing data:', err)
      error.value = 'Не удалось обновить данные.'
    } finally {
      loading.value = false
    }
  }

  // Watch for tab changes to load data as needed and update URL hash
  watch(activeTab, newTab => {
    if (newTab === 'logs' && (!logs.value || logs.value.length === 0)) {
      // Logs will be loaded by the LogsTab component
    }

    // Update URL hash when tab changes
    router.replace({ hash: `#${newTab}` })
  })

  // Redirect to login if not logged in and load data
  onMounted(() => {
    if (!isLoggedIn.value) {
      navigateTo('/login')
    } else {
      // Check if there's a hash in the URL and set the activeTab accordingly
      const hash = route.hash
      if (hash && hash.startsWith('#')) {
        const tabName = hash.substring(1) // Remove the # character
        // Check if the tab exists in our tabs
        const validTabs = ['overview', 'users', 'groups', 'shares', 'sessions', 'logs']
        if (validTabs.includes(tabName)) {
          activeTab.value = tabName
        }
      }

      refreshData()
    }
  })
</script>

<style scoped>
  /* :deep() нужен, чтобы правило прошло сквозь v-table shadow-DOM-подобную структуру */
  :deep(.v-table tbody tr:nth-child(odd)) {
    background: rgba(var(--v-theme-on-surface), 0.04); /* выберите любую палитру */
  }
</style>
