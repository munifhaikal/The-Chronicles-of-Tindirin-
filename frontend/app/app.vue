<script setup lang="ts">
import { storeToRefs } from 'pinia'

const authStore = useAuthStore()
const { user } = storeToRefs(authStore)
</script>

<template>
  <UApp>
    <AppNav v-if="user" />
    <NuxtPage />
    <SetupModal />
  </UApp>
</template>
