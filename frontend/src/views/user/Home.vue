<template>
  <div class="container mt-4">
    <h2>欢迎来到计算机教材知识图谱问答系统</h2>
    <div class="row mt-4">
      <div class="col-md-6 mb-4">
        <div class="card shadow-sm">
          <div class="card-body text-center">
            <h5 class="card-title">知识节点</h5>
            <p class="display-4 text-primary">{{ stats.kg_nodes }}</p>
          </div>
        </div>
      </div>
      <div class="col-md-6 mb-4">
        <div class="card shadow-sm">
          <div class="card-body text-center">
            <h5 class="card-title">知识关联</h5>
            <p class="display-4 text-info">{{ stats.kg_relationships }}</p>
          </div>
        </div>
      </div>
    </div>
    
    <div class="row">
      <div class="col-12 text-center mt-5">
        <router-link to="/user/chat" class="btn btn-primary btn-lg px-5">开始智能问答</router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const stats = ref({
  kg_nodes: 0,
  kg_relationships: 0
})

onMounted(async () => {
  try {
    const res = await axios.get('/api/stats')
    stats.value = res.data
  } catch (e) {
    console.error(e)
  }
})
</script>
