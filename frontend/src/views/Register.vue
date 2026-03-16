<template>
  <div class="container d-flex justify-content-center align-items-center vh-100">
    <div class="card shadow" style="width: 400px;">
      <div class="card-body">
        <h3 class="card-title text-center mb-4">注册</h3>
        <form @submit.prevent="handleRegister">
          <div class="mb-3">
            <label class="form-label">用户名</label>
            <input type="text" class="form-control" v-model="username" required>
          </div>
          <div class="mb-3">
            <label class="form-label">密码</label>
            <input type="password" class="form-control" v-model="password" required>
          </div>
          <div class="d-grid gap-2">
            <button type="submit" class="btn btn-success">注册</button>
            <router-link to="/login" class="btn btn-link">已有账号？去登录</router-link>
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

const handleRegister = async () => {
  try {
    await authStore.register(username.value, password.value)
    alert('注册成功，请登录')
    router.push('/login')
  } catch (error) {
    alert('注册失败: ' + (error.response?.data?.msg || 'Unknown error'))
  }
}
</script>
