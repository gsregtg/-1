<template>
  <div>
    <h2>文档管理</h2>
    <div class="card mb-4">
      <div class="card-body">
        <h5 class="card-title">上传新文档 (支持批量)</h5>
        <div class="input-group mb-3">
          <input type="file" class="form-control" ref="fileInput" multiple @change="handleFileChange">
          <button class="btn btn-primary" @click="uploadFiles" :disabled="selectedFiles.length === 0">
            上传 ({{ selectedFiles.length }})
          </button>
        </div>
      </div>
    </div>
    
    <div class="card">
      <div class="card-body">
        <h5 class="card-title">文档列表</h5>
        <div class="mb-3" v-if="selectedFilesList.length > 0">
            <button class="btn btn-danger btn-sm" @click="bulkDelete">
                <i class="bi bi-trash"></i> 批量删除 ({{ selectedFilesList.length }})
            </button>
        </div>
        <table class="table">
          <thead>
            <tr>
              <th style="width: 40px;"><input type="checkbox" @change="toggleAll" :checked="allSelected"></th>
              <th>ID</th>
              <th>文件名</th>
              <th>上传时间</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="doc in documents" :key="doc.id">
              <td><input type="checkbox" v-model="selectedFilesList" :value="doc.id"></td>
              <td>{{ doc.id }}</td>
              <td>
                  <a href="#" @click.prevent="viewDocument(doc)">{{ doc.filename }}</a>
              </td>
              <td>{{ new Date(doc.upload_date).toLocaleString() }}</td>
              <td>
                <span :class="doc.processed ? 'badge bg-success' : 'badge bg-warning'">
                  {{ doc.processed ? '已处理' : '待处理' }}
                </span>
              </td>
              <td>
                <button class="btn btn-sm btn-info me-1" @click="viewDocument(doc)">查看</button>
                <button class="btn btn-sm btn-danger" @click="deleteDocument(doc.id)">删除</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- View Document Modal -->
    <div class="modal fade" id="viewDocModal" tabindex="-1" aria-hidden="true" ref="viewDocModalRef">
      <div class="modal-dialog modal-lg modal-dialog-scrollable">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">{{ currentDoc?.filename }}</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <div class="modal-body">
            <div class="row h-100">
                <!-- Left: Content -->
                <div class="col-md-8 border-end d-flex flex-column" style="height: 60vh;">
                    <h6>原文内容</h6>
                    <div v-if="loadingContent" class="text-center p-5 flex-grow-1">
                        <div class="spinner-border text-primary" role="status"></div>
                    </div>
                    <pre v-else class="bg-light p-3 border rounded flex-grow-1 overflow-auto" style="white-space: pre-wrap;">{{ docContent || '暂无内容或无法读取' }}</pre>
                </div>
                
                <!-- Right: Summary -->
                <div class="col-md-4 d-flex flex-column" style="height: 60vh;">
                    <div class="d-flex justify-content-between align-items-center mb-2">
                        <h6 class="mb-0">文档摘要</h6>
                        <button class="btn btn-sm btn-outline-primary" @click="generateSummary" :disabled="generatingSummary">
                            <span v-if="generatingSummary" class="spinner-border spinner-border-sm me-1"></span>
                            <i class="bi bi-magic"></i> AI 生成
                        </button>
                    </div>
                    
                    <div class="flex-grow-1 border rounded p-3 overflow-auto bg-light">
                        <div v-if="docSummary">
                            {{ docSummary }}
                        </div>
                        <div v-else class="text-muted text-center mt-5">
                            <small>暂无摘要，请点击右上角生成</small>
                        </div>
                    </div>
                </div>
            </div>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">关闭</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import axios from 'axios'
import { Modal } from 'bootstrap'

const documents = ref([])
const selectedFiles = ref([])
const fileInput = ref(null)

// Selection for bulk delete
const selectedFilesList = ref([])
const allSelected = computed(() => documents.value.length > 0 && selectedFilesList.value.length === documents.value.length)

// View Modal
const viewDocModalRef = ref(null)
let viewDocModal = null
const currentDoc = ref(null)
const viewMode = ref('text')
const docContent = ref('')
const docSummary = ref('')
const loadingContent = ref(false)
const generatingSummary = ref(false)

onMounted(() => {
    fetchDocuments()
    viewDocModal = new Modal(viewDocModalRef.value)
})

function toggleAll(e) {
    if (e.target.checked) {
        selectedFilesList.value = documents.value.map(d => d.id)
    } else {
        selectedFilesList.value = []
    }
}

async function bulkDelete() {
    if (selectedFilesList.value.length === 0) return
    if (!confirm(`确定要删除选中的 ${selectedFilesList.value.length} 个文档吗？`)) return
    
    try {
        await axios.delete('/api/kg/documents', {
            data: { doc_ids: selectedFilesList.value }
        })
        alert("批量删除成功")
        selectedFilesList.value = []
        fetchDocuments()
    } catch (e) {
        console.error("Bulk delete failed", e)
        alert("删除失败: " + (e.response?.data?.msg || e.message))
    }
}

async function viewDocument(doc) {
    currentDoc.value = doc
    viewMode.value = 'text'
    docContent.value = ''
    docSummary.value = doc.summary || '' // Load existing summary
    viewDocModal.show()
    
    loadingContent.value = true
    try {
        const res = await axios.get(`/api/kg/documents/${doc.id}/content`)
        docContent.value = res.data.content
    } catch (e) {
        docContent.value = "获取内容失败: " + (e.response?.data?.msg || e.message)
    } finally {
        loadingContent.value = false
    }
}

async function generateSummary() {
    // if (!docContent.value) return // No longer strictly needed if backend reads file, but good check
    if (!currentDoc.value) return
    
    generatingSummary.value = true
    try {
        // Use new endpoint that saves to DB
        const res = await axios.post(`/api/kg/documents/${currentDoc.value.id}/summarize`)
        docSummary.value = res.data.summary
        
        // Update local list
        const doc = documents.value.find(d => d.id === currentDoc.value.id)
        if (doc) {
            doc.summary = res.data.summary
        }
    } catch (e) {
        alert("生成摘要失败: " + (e.response?.data?.msg || e.message))
    } finally {
        generatingSummary.value = false
    }
}

async function fetchDocuments() {
  try {
    const res = await axios.get('/api/kg/documents')
    documents.value = res.data
  } catch (e) {
    console.error(e)
  }
}

async function deleteDocument(docId) {
  if (!confirm("确定要删除这个文档吗？这将同时删除相关的知识图谱数据。")) return
  
  try {
    await axios.delete(`/api/kg/documents/${docId}`)
    alert("删除成功")
    fetchDocuments()
  } catch (e) {
    console.error("Delete failed", e)
    alert("删除失败: " + (e.response?.data?.msg || e.message))
  }
}

function handleFileChange(event) {
  selectedFiles.value = Array.from(event.target.files)
}

async function uploadFiles() {
  if (selectedFiles.value.length === 0) return
  
  const formData = new FormData()
  selectedFiles.value.forEach(file => {
    formData.append('files', file)
  })
  
  try {
    const res = await axios.post('/api/kg/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
    
    let msg = res.data.msg
    if (res.data.errors && res.data.errors.length > 0) {
        msg += "\n部分失败:\n" + res.data.errors.join("\n")
    }
    
    alert(msg)
    selectedFiles.value = []
    fileInput.value.value = ''
    fetchDocuments()
  } catch (e) {
    console.error("Upload error details:", e)
    let errorMsg = '上传失败'
    if (e.response) {
        errorMsg += `: ${e.response.status} ${e.response.statusText}`
        if (e.response.data && e.response.data.msg) {
            errorMsg += `\n原因: ${e.response.data.msg}`
        }
        if (e.response.data && e.response.data.errors) {
            errorMsg += `\n详情: ${e.response.data.errors.join('\n')}`
        }
    } else if (e.request) {
        errorMsg += ': 服务器无响应'
    } else {
        errorMsg += `: ${e.message}`
    }
    alert(errorMsg)
  }
}
</script>
