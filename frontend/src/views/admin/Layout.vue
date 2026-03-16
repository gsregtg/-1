<template>
  <div class="d-flex" style="height: 100vh;">
    <!-- Sidebar -->
    <div class="bg-dark text-white p-3" style="width: 250px;">
      <h4>管理后台</h4>
      <hr>
      <ul class="nav flex-column">
        <li class="nav-item">
          <router-link class="nav-link text-white" to="/admin/dashboard">
            <i class="bi bi-speedometer2 me-2"></i> 首页
          </router-link>
        </li>
        <li class="nav-item">
          <router-link class="nav-link text-white" to="/admin/docs">
            <i class="bi bi-file-earmark-text me-2"></i> 文档管理
          </router-link>
        </li>
        <li class="nav-item">
          <router-link class="nav-link text-white" to="/admin/kg">
            <i class="bi bi-diagram-3 me-2"></i> 知识图谱管理
          </router-link>
        </li>
        <li class="nav-item">
          <router-link class="nav-link text-white" to="/admin/vis">
            <i class="bi bi-share me-2"></i> 图谱可视化
          </router-link>
        </li>
        <li class="nav-item">
          <router-link class="nav-link text-white" to="/admin/chat">
            <i class="bi bi-chat-dots me-2"></i> 知识问答
          </router-link>
        </li>
        <li class="nav-item">
          <router-link class="nav-link text-white" to="/admin/profile">
            <i class="bi bi-person me-2"></i> 个人中心
          </router-link>
        </li>
        <li class="nav-item">
          <router-link class="nav-link text-white" to="/admin/users">
            <i class="bi bi-people me-2"></i> 用户管理
          </router-link>
        </li>
      </ul>
      <hr>
      <button class="btn btn-danger w-100" @click="handleLogout">退出登录</button>
    </div>

    <!-- Main Content -->
    <div class="flex-grow-1 overflow-auto bg-light">
      <nav class="navbar navbar-light bg-white shadow-sm px-4">
        <span class="navbar-brand mb-0 h1">计算机教材知识图谱问答系统</span>
        <span>管理员: {{ authStore.user?.username }}</span>
      </nav>
      <div class="p-4">
        <router-view></router-view>
      </div>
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
  background-color: #0d6efd;
  border-radius: 5px;
}
</style>
