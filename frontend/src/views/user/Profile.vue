<template>
  <div class="container mt-4">
    <h2>个人中心</h2>
    <div class="card mt-4 shadow-sm" style="max-width: 500px;">
      <div class="card-body">
        <p><strong>用户名:</strong> {{ authStore.user?.username }}</p>
        <p><strong>角色:</strong> {{ authStore.user?.role }}</p>
        <p><strong>注册时间:</strong> {{ new Date(authStore.user?.created_at).toLocaleString() }}</p>
        <hr>
        <button class="btn btn-warning">修改密码</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useAuthStore } from '../../stores/auth'
const authStore = useAuthStore()
</script>
