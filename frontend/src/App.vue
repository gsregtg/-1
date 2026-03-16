<template>
  <router-view></router-view>
</template>

<script setup>
import { onMounted } from 'vue'
import axios from 'axios'
import { useAuthStore } from './stores/auth'

const authStore = useAuthStore()

onMounted(() => {
  // Setup Axios interceptor to add token
  axios.interceptors.request.use(config => {
    if (authStore.token) {
      config.headers.Authorization = `Bearer ${authStore.token}`
    }
    return config
  })
})
</script>

<style>
body {
  background-color: #f8f9fa;
}
</style>
