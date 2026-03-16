<template>
  <div class="d-flex h-100">
    <!-- Sidebar: Chat History -->
    <div class="border-end d-flex flex-column" style="width: 250px; background-color: #f8f9fa;">
      <div class="p-3 border-bottom">
        <button class="btn btn-primary w-100" @click="startNewChat">
          <i class="bi bi-plus-lg"></i> 新建对话
        </button>
      </div>
      <div class="flex-grow-1 overflow-auto">
        <div v-if="sessions.length === 0" class="text-center text-muted mt-3 p-2">
          <small>暂无历史对话</small>
        </div>
        <div 
          v-for="session in sessions" 
          :key="session.id" 
          class="p-2 border-bottom cursor-pointer session-item"
          :class="{ 'bg-white': currentSessionId === session.id, 'fw-bold': currentSessionId === session.id }"
          @click="loadSession(session.id)"
          style="cursor: pointer;"
        >
          <div class="d-flex justify-content-between align-items-center">
             <!-- Title / Edit Mode -->
             <div v-if="editingSessionId === session.id" class="flex-grow-1 me-2">
                <input 
                  type="text" 
                  class="form-control form-control-sm" 
                  v-model="editingTitle" 
                  @blur="saveSessionTitle(session)" 
                  @keyup.enter="saveSessionTitle(session)"
                  ref="editTitleInput"
                >
             </div>
             <div v-else class="text-truncate flex-grow-1" :title="session.title" @dblclick="startEditing(session)">
                {{ session.title }}
             </div>
             
             <!-- Buttons -->
             <div class="d-flex" v-if="editingSessionId !== session.id">
                <button class="btn btn-sm text-secondary me-1 edit-btn" @click.stop="startEditing(session)" title="重命名">
                  <i class="bi bi-pencil"></i>
                </button>
                <button class="btn btn-sm text-danger delete-btn" @click.stop="deleteSession(session.id)" title="删除对话">
                  <i class="bi bi-trash"></i>
                </button>
             </div>
          </div>
          <small class="text-muted" style="font-size: 0.75rem;">{{ formatDate(session.updated_at) }}</small>
        </div>
      </div>
    </div>

    <!-- Main Chat Area -->
    <div class="flex-grow-1 d-flex flex-column">
      <div class="flex-grow-1 overflow-auto p-3 bg-white mb-3" ref="messagesRef">
        <div v-if="!currentSessionId" class="text-center text-muted mt-5">
           <h4>请选择一个对话或新建对话</h4>
        </div>
        <div v-else-if="messages.length === 0" class="text-center text-muted mt-5">
          <h4>有什么关于计算机教材的问题吗？</h4>
          <p>我可以基于知识图谱为您解答。</p>
        </div>
        
        <div v-for="(msg, index) in messages" :key="index" class="mb-3 d-flex" :class="msg.role === 'user' ? 'justify-content-end' : 'justify-content-start'">
          <div class="card shadow-sm" :class="msg.role === 'user' ? 'bg-primary text-white' : 'bg-light'" style="max-width: 75%;">
            <div class="card-body py-2 px-3">
              <p class="mb-0" style="white-space: pre-wrap;">{{ msg.content }}</p>
              <!-- Knowledge Graph Context Display -->
              <div v-if="msg.role === 'assistant' && msg.context && msg.context.length > 0" class="mt-2 pt-2 border-top border-secondary">
                 <small class="d-block fw-bold mb-1"><i class="bi bi-diagram-3"></i> 知识图谱推理路径:</small>
                 <ul class="list-unstyled mb-0 ps-2" style="font-size: 0.85rem;">
                   <li v-for="(triple, tIdx) in msg.context" :key="tIdx" class="text-truncate">
                     {{ triple }}
                   </li>
                 </ul>
              </div>
            </div>
          </div>
        </div>
        
        <div v-if="loading" class="text-center text-muted">
          <div class="spinner-border spinner-border-sm" role="status"></div> 正在思考...
        </div>
      </div>
      
      <div class="p-3 border-top bg-light">
        <div class="input-group">
          <input type="text" class="form-control" v-model="input" @keyup.enter="sendMessage" placeholder="输入你的问题..." :disabled="loading || !currentSessionId">
          <button class="btn btn-primary" @click="sendMessage" :disabled="loading || !input.trim() || !currentSessionId">
            <i class="bi bi-send"></i> 发送
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick, onMounted } from 'vue'
import axios from 'axios'

const sessions = ref([])
const currentSessionId = ref(null)
const messages = ref([])
const input = ref('')
const loading = ref(false)
const messagesRef = ref(null)

// Editing state
const editingSessionId = ref(null)
const editingTitle = ref('')
const editTitleInput = ref(null)

onMounted(async () => {
  await fetchSessions()
  // Automatically start new chat if no sessions
  if (sessions.value.length === 0) {
    startNewChat()
  } else {
    // Load first session
    loadSession(sessions.value[0].id)
  }
})

const fetchSessions = async () => {
  try {
    const res = await axios.get('/api/chat/sessions')
    sessions.value = res.data
  } catch (e) {
    console.error("Failed to fetch sessions", e)
  }
}

const startNewChat = async () => {
  try {
    const res = await axios.post('/api/chat/sessions')
    const newSession = res.data
    sessions.value.unshift(newSession)
    currentSessionId.value = newSession.id
    messages.value = []
  } catch (e) {
    console.error("Failed to create session", e)
    alert("创建新对话失败")
  }
}

const loadSession = async (sessionId) => {
  currentSessionId.value = sessionId
  messages.value = [] // Clear first
  try {
    const res = await axios.get(`/api/chat/sessions/${sessionId}/messages`)
    messages.value = res.data
    scrollToBottom()
  } catch (e) {
    console.error("Failed to load messages", e)
  }
}

const startEditing = (session) => {
  editingSessionId.value = session.id
  editingTitle.value = session.title
  nextTick(() => {
    // Focus input if possible (refs inside v-for are arrays)
    if (editTitleInput.value && editTitleInput.value.length > 0) {
        // In Vue 3 refs in v-for are arrays, but here we only have one input rendered at a time due to v-if
        // Actually, since v-if switches, the ref array might behave differently or just be the element.
        // Let's try to access the last element or the element itself.
        const el = Array.isArray(editTitleInput.value) ? editTitleInput.value[0] : editTitleInput.value
        el?.focus()
    }
  })
}

const saveSessionTitle = async (session) => {
  if (!editingTitle.value.trim()) {
      editingSessionId.value = null
      return
  }
  
  if (editingTitle.value.trim() === session.title) {
      editingSessionId.value = null
      return
  }
  
  try {
      await axios.put(`/api/chat/sessions/${session.id}`, { title: editingTitle.value })
      session.title = editingTitle.value
  } catch (e) {
      console.error("Failed to update title", e)
      alert("修改标题失败")
  } finally {
      editingSessionId.value = null
  }
}

const deleteSession = async (sessionId) => {
  if (!confirm("确定要删除这个对话吗？")) return
  
  try {
    await axios.delete(`/api/chat/sessions/${sessionId}`)
    sessions.value = sessions.value.filter(s => s.id !== sessionId)
    if (currentSessionId.value === sessionId) {
      currentSessionId.value = null
      messages.value = []
      // If there are other sessions, select first
      if (sessions.value.length > 0) {
        loadSession(sessions.value[0].id)
      }
    }
  } catch (e) {
    console.error("Failed to delete session", e)
    alert("删除失败")
  }
}

const scrollToBottom = async () => {
  await nextTick()
  if (messagesRef.value) {
    messagesRef.value.scrollTop = messagesRef.value.scrollHeight
  }
}

const sendMessage = async () => {
  if (!input.value.trim() || loading.value || !currentSessionId.value) return
  
  const question = input.value
  // Optimistic update
  messages.value.push({ role: 'user', content: question })
  input.value = ''
  loading.value = true
  scrollToBottom()
  
  try {
    const res = await axios.post(`/api/chat/sessions/${currentSessionId.value}/messages`, { question })
    // Update messages with server response (which includes ID and proper timestamps)
    // Actually, we can just push the bot response, but for correctness let's use what we have.
    // The server returns user_msg and bot_msg.
    // Let's replace our optimistic user message with the real one if we wanted IDs, but for now simple push is fine.
    // Wait, let's just push the answer.
    messages.value.push({ 
        role: 'assistant', 
        content: res.data.answer,
        context: res.data.context // Store context to display
    })
    
    // Refresh sessions list to update title if it was "New Chat"
    fetchSessions()
  } catch (e) {
    messages.value.push({ role: 'assistant', content: '抱歉，系统出错了: ' + (e.response?.data?.msg || e.message) })
  } finally {
    loading.value = false
    scrollToBottom()
  }
}

const formatDate = (isoString) => {
  if (!isoString) return ''
  const date = new Date(isoString)
  return date.toLocaleString()
}
</script>

<style scoped>
.session-item:hover {
  background-color: #e9ecef;
}
.delete-btn, .edit-btn {
  opacity: 0;
  transition: opacity 0.2s;
}
.session-item:hover .delete-btn,
.session-item:hover .edit-btn {
  opacity: 1;
}
</style>
