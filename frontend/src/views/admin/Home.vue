<template>
  <div class="row">
    <div class="col-md-3 mb-4">
      <div class="card text-white bg-primary">
        <div class="card-body">
          <h5 class="card-title">用户总数</h5>
          <p class="card-text display-4">{{ stats.user_count }}</p>
        </div>
      </div>
    </div>
    <div class="col-md-3 mb-4">
      <div class="card text-white bg-success">
        <div class="card-body">
          <h5 class="card-title">文档总数</h5>
          <p class="card-text display-4">{{ stats.document_count }}</p>
        </div>
      </div>
    </div>
    <div class="col-md-3 mb-4">
      <div class="card text-white bg-warning">
        <div class="card-body">
          <h5 class="card-title">图谱节点</h5>
          <p class="card-text display-4">{{ stats.kg_nodes }}</p>
        </div>
      </div>
    </div>
    <div class="col-md-3 mb-4">
      <div class="card text-white bg-info">
        <div class="card-body">
          <h5 class="card-title">图谱关系</h5>
          <p class="card-text display-4">{{ stats.kg_relationships }}</p>
        </div>
      </div>
    </div>
  </div>
  
  <div class="row">
    <div class="col-md-12">
      <div class="card">
        <div class="card-body">
          <h5 class="card-title">系统概览</h5>
          <div ref="chartRef" style="height: 400px;"></div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import * as echarts from 'echarts'

const stats = ref({
  user_count: 0,
  document_count: 0,
  kg_nodes: 0,
  kg_relationships: 0
})

const chartRef = ref(null)

onMounted(async () => {
  try {
    const res = await axios.get('/api/stats')
    stats.value = res.data
    
    initChart()
  } catch (e) {
    console.error(e)
  }
})

const initChart = () => {
  const chart = echarts.init(chartRef.value)
  const option = {
    title: { text: '知识图谱统计' },
    tooltip: {},
    xAxis: {
      data: ['用户', '文档', '节点', '关系']
    },
    yAxis: {},
    series: [
      {
        name: '数量',
        type: 'bar',
        data: [
          stats.value.user_count, 
          stats.value.document_count, 
          stats.value.kg_nodes, 
          stats.value.kg_relationships
        ],
        itemStyle: {
          color: '#5470C6'
        }
      }
    ]
  }
  chart.setOption(option)
}
</script>
