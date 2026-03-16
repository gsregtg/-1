<template>
  <div class="d-flex flex-column" style="height: 100vh;">
    <nav class="navbar navbar-expand-lg navbar-dark bg-primary px-4">
      <div class="container-fluid">
        <a class="navbar-brand" href="#">计算机教材知识图谱问答系统</a>
        <div class="collapse navbar-collapse">
          <ul class="navbar-nav me-auto mb-2 mb-lg-0">
            <li class="nav-item">
              <router-link class="nav-link" to="/user/home">首页</router-link>
            </li>
            <li class="nav-item">
              <router-link class="nav-link" to="/user/chat">智能问答</router-link>
            </li>
            <li class="nav-item">
              <router-link class="nav-link" to="/user/profile">个人中心</router-link>
            </li>
          </ul>
          <span class="text-white me-3">欢迎, {{ authStore.user?.username }}</span>
          <button class="btn btn-outline-light btn-sm" @click="handleLogout">退出</button>
        </div>
      </div>
    </nav>

    <div class="flex-grow-1 overflow-hidden bg-light">
      <router-view></router-view>
    </div>
  </div>
</template>

<script setup>
import { useAuthStore } from '../../stores/auth'
import { useRouter } from 'vue-router'

const authStore = useAuthStore()
const router = useRouter()

const handleLogout = () => {
  authStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.nav-link.router-link-active {
  font-weight: bold;
  color: white !important;
}
</style>
