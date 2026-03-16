<template>
  <div>
    <h2>用户管理</h2>
    
    <div class="card mb-4">
      <div class="card-body">
        <h5 class="card-title">用户列表</h5>
        <div class="mb-3">
          <button class="btn btn-primary btn-sm" @click="openCreateModal">
            <i class="bi bi-person-plus"></i> 创建新用户
          </button>
        </div>
        
        <table class="table">
          <thead>
            <tr>
              <th>ID</th>
              <th>用户名</th>
              <th>角色</th>
              <th>状态</th>
              <th>注册时间</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="user in users" :key="user.id">
              <td>{{ user.id }}</td>
              <td>{{ user.username }}</td>
              <td>
                <span :class="user.role === 'admin' ? 'badge bg-danger' : 'badge bg-secondary'">
                  {{ user.role }}
                </span>
              </td>
              <td>
                <span :class="user.is_active ? 'badge bg-success' : 'badge bg-secondary'">
                  {{ user.is_active ? '启用' : '禁用' }}
                </span>
              </td>
              <td>{{ new Date(user.created_at).toLocaleString() }}</td>
              <td>
                <button class="btn btn-sm btn-outline-warning me-1" @click="openResetPasswordModal(user)" title="重置密码">
                   <i class="bi bi-key"></i>
                </button>
                <button 
                  class="btn btn-sm me-1" 
                  :class="user.is_active ? 'btn-outline-secondary' : 'btn-outline-success'"
                  @click="toggleStatus(user)"
                  :title="user.is_active ? '禁用' : '启用'"
                  :disabled="isCurrentUser(user)"
                >
                  <i :class="user.is_active ? 'bi bi-slash-circle' : 'bi bi-check-circle'"></i>
                </button>
                <button 
                  class="btn btn-sm btn-outline-danger" 
                  @click="deleteUser(user)"
                  :disabled="isCurrentUser(user)"
                  title="删除"
                >
                  <i class="bi bi-trash"></i>
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Create User Modal -->
    <div class="modal fade" id="createUserModal" tabindex="-1" aria-hidden="true" ref="createUserModalRef">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">创建新用户</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <div class="modal-body">
            <div class="mb-3">
              <label class="form-label">用户名</label>
              <input type="text" class="form-control" v-model="newUser.username">
            </div>
            <div class="mb-3">
              <label class="form-label">密码</label>
              <input type="password" class="form-control" v-model="newUser.password">
            </div>
            <div class="mb-3">
              <label class="form-label">角色</label>
              <select class="form-select" v-model="newUser.role">
                <option value="user">普通用户 (User)</option>
                <option value="admin">管理员 (Admin)</option>
              </select>
            </div>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">取消</button>
            <button type="button" class="btn btn-primary" @click="createUser">创建</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Reset Password Modal -->
    <div class="modal fade" id="resetPasswordModal" tabindex="-1" aria-hidden="true" ref="resetPasswordModalRef">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">重置密码 - {{ selectedUser?.username }}</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <div class="modal-body">
            <div class="mb-3">
              <label class="form-label">新密码</label>
              <input type="password" class="form-control" v-model="newPassword">
            </div>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">取消</button>
            <button type="button" class="btn btn-warning" @click="resetPassword">重置</button>
          </div>
        </div>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { Modal } from 'bootstrap'
import { useAuthStore } from '../../stores/auth'

const authStore = useAuthStore()
const users = ref([])

// Modals
const createUserModalRef = ref(null)
const resetPasswordModalRef = ref(null)
let createUserModal = null
let resetPasswordModal = null

// Form Data
const newUser = ref({ username: '', password: '', role: 'user' })
const selectedUser = ref(null)
const newPassword = ref('')

onMounted(() => {
  fetchUsers()
  createUserModal = new Modal(createUserModalRef.value)
  resetPasswordModal = new Modal(resetPasswordModalRef.value)
})

function isCurrentUser(user) {
    return user.username === authStore.user?.username
}

async function fetchUsers() {
  try {
    const res = await axios.get('/api/users')
    users.value = res.data
  } catch (e) {
    console.error("Fetch users failed", e)
  }
}

function openCreateModal() {
  newUser.value = { username: '', password: '', role: 'user' }
  createUserModal.show()
}

async function createUser() {
  if (!newUser.value.username || !newUser.value.password) {
    alert("用户名和密码不能为空")
    return
  }
  
  try {
    await axios.post('/api/users', newUser.value)
    alert("用户创建成功")
    createUserModal.hide()
    fetchUsers()
  } catch (e) {
    alert("创建失败: " + (e.response?.data?.msg || e.message))
  }
}

async function toggleStatus(user) {
  const action = user.is_active ? '禁用' : '启用'
  if (!confirm(`确定要${action}用户 ${user.username} 吗？`)) return
  
  try {
    await axios.put(`/api/users/${user.id}/status`, { is_active: !user.is_active })
    user.is_active = !user.is_active
  } catch (e) {
    alert("操作失败: " + (e.response?.data?.msg || e.message))
  }
}

function openResetPasswordModal(user) {
  selectedUser.value = user
  newPassword.value = ''
  resetPasswordModal.show()
}

async function resetPassword() {
  if (!newPassword.value) {
    alert("请输入新密码")
    return
  }
  
  try {
    await axios.put(`/api/users/${selectedUser.value.id}/reset-password`, { password: newPassword.value })
    alert("密码重置成功")
    resetPasswordModal.hide()
  } catch (e) {
    alert("重置失败: " + (e.response?.data?.msg || e.message))
  }
}

async function deleteUser(user) {
  if (!confirm(`确定要删除用户 ${user.username} 吗？此操作不可撤销！`)) return
  
  try {
    await axios.delete(`/api/users/${user.id}`)
    alert("删除成功")
    fetchUsers()
  } catch (e) {
    alert("删除失败: " + (e.response?.data?.msg || e.message))
  }
}
</script>