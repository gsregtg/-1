<template>
  <div class="container d-flex justify-content-center align-items-center vh-100">
    <div class="card shadow" style="width: 400px;">
      <div class="card-body">
        <h3 class="card-title text-center mb-4">登录</h3>
        <form @submit.prevent="handleLogin">
          <div class="mb-3">
            <label class="form-label">用户名</label>
            <input type="text" class="form-control" v-model="username" required>
          </div>
          <div class="mb-3">
            <label class="form-label">密码</label>
            <input type="password" class="form-control" v-model="password" required>
          </div>
          <div class="d-grid gap-2">
            <button type="submit" class="btn btn-primary">登录</button>
            <router-link to="/register" class="btn btn-link">注册账号</router-link>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const username = ref('')
const password = ref('')
const router = useRouter()
const authStore = useAuthStore()

const handleLogin = async () => {
  const success = await authStore.login(username.value, password.value)
  if (success) {
    if (authStore.isAdmin) {
      router.push('/admin/dashboard')
    } else {
      router.push('/user/home')
    }
  } else {
    alert('登录失败，请检查用户名或密码')
  }
}
</script>
