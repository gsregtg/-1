<template>
  <div>
    <h2>知识图谱管理</h2>
    <div class="alert alert-info">
      在此页面可以触发知识图谱构建任务。构建完成后，文档状态将更新为“已处理”。
    </div>
    
    <div class="card mb-4">
      <div class="card-body">
        <h5 class="card-title">构建选项</h5>
        <div class="d-flex gap-3">
            <button class="btn btn-primary" @click="startFullBuild" :disabled="loading">
                <i class="bi bi-database-fill-gear"></i> 全量构建
            </button>
            <button class="btn btn-success" @click="startIncrementalBuild" :disabled="loading || selectedDocs.length === 0">
                <i class="bi bi-plus-circle"></i> 增量构建 ({{ selectedDocs.length }})
            </button>
            <button class="btn btn-danger ms-auto" @click="clearGraph" :disabled="loading">
                <i class="bi bi-trash-fill"></i> 清空知识图谱
            </button>
        </div>
        
        <!-- Progress Bar -->
        <div v-if="loading" class="mt-4">
            <div class="d-flex justify-content-between mb-1">
                <span class="text-primary">{{ progressMessage }}</span>
                <span class="text-primary">{{ progress }}%</span>
            </div>
            <div class="progress" style="height: 20px;">
                <div class="progress-bar progress-bar-striped progress-bar-animated" role="progressbar" 
                    :style="{ width: progress + '%' }" :aria-valuenow="progress" aria-valuemin="0" aria-valuemax="100">
                </div>
            </div>
        </div>
        
      </div>
    </div>

    <div class="card">
        <div class="card-body">
            <h5 class="card-title">文档选择 (用于增量构建)</h5>
            <table class="table">
                <thead>
                    <tr>
                        <th style="width: 50px;"><input type="checkbox" @change="toggleAll" :checked="allSelected"></th>
                        <th>文件名</th>
                        <th>状态</th>
                        <th>上传时间</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="doc in documents" :key="doc.id">
                        <td><input type="checkbox" v-model="selectedDocs" :value="doc.id"></td>
                        <td>{{ doc.filename }}</td>
                        <td>
                            <span :class="doc.processed ? 'badge bg-success' : 'badge bg-warning'">
                                {{ doc.processed ? '已构建' : '未构建' }}
                            </span>
                        </td>
                        <td>{{ new Date(doc.upload_date).toLocaleString() }}</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import axios from 'axios'
import { useAuthStore } from '../../stores/auth'

const authStore = useAuthStore()
const documents = ref([])
const selectedDocs = ref([])
const loading = ref(false)
const progress = ref(0)
const progressMessage = ref('')

const allSelected = computed(() => {
    return documents.value.length > 0 && selectedDocs.value.length === documents.value.length
})

onMounted(fetchDocuments)

async function fetchDocuments() {
    try {
        const res = await axios.get('/api/kg/documents')
        documents.value = res.data
    } catch (e) {
        console.error(e)
    }
}

function toggleAll(e) {
    if (e.target.checked) {
        selectedDocs.value = documents.value.map(d => d.id)
    } else {
        selectedDocs.value = []
    }
}

async function startFullBuild() {
    if (!confirm('确定要重新构建所有文档的知识图谱吗？这可能需要一些时间。')) return
    await buildKG('full')
}

async function startIncrementalBuild() {
    await buildKG('incremental', selectedDocs.value)
}

async function clearGraph() {
    if (!confirm('严重警告：这将清空所有知识图谱数据（节点和关系）！\n此操作不可撤销！\n\n确定要继续吗？')) return
    
    loading.value = true
    try {
        const res = await axios.delete('/api/kg/graph')
        alert(res.data.msg)
        // Reset document status locally or fetch
        await fetchDocuments()
    } catch (e) {
        alert('清空失败: ' + (e.response?.data?.msg || e.message))
    } finally {
        loading.value = false
    }
}

async function buildKG(type, docIds = []) {
    loading.value = true
    progress.value = 0
    progressMessage.value = '准备开始...'
    
    try {
        // Use fetch instead of axios for streaming response
        const response = await fetch('/api/kg/build', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authStore.token}`
            },
            body: JSON.stringify({
                type: type,
                doc_ids: docIds
            })
        })

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`)
        }

        const reader = response.body.getReader()
        const decoder = new TextDecoder()
        
        while (true) {
            const { value, done } = await reader.read()
            if (done) break
            
            const chunk = decoder.decode(value, { stream: true })
            // Handle multiple JSON objects in one chunk
            const lines = chunk.split('\n').filter(line => line.trim() !== '')
            
            for (const line of lines) {
                try {
                    const data = JSON.parse(line)
                    if (data.progress !== undefined) {
                        progress.value = data.progress
                    }
                    if (data.message) {
                        progressMessage.value = data.message
                    }
                    if (data.status === 'error') {
                        console.error(data.message)
                    }
                } catch (e) {
                    console.error("Error parsing chunk", e)
                }
            }
        }
        
        // Refresh list to show updated status
        await fetchDocuments()
        selectedDocs.value = []
        
        setTimeout(() => {
            alert('构建完成！')
            loading.value = false
        }, 500)
        
    } catch (e) {
        alert('构建失败: ' + e.message)
        loading.value = false
    }
}
</script>
