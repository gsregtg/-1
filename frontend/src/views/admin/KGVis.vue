<template>
  <div class="h-100 d-flex flex-column">
    <div class="d-flex justify-content-between align-items-center mb-3">
      <h2>知识图谱可视化</h2>
      <div class="d-flex align-items-center gap-3">
        <span class="text-muted" v-if="stats.nodes > 0">节点: {{ stats.nodes }} | 关系: {{ stats.links }}</span>
        <button class="btn btn-outline-primary btn-sm" @click="fetchData">刷新数据</button>
      </div>
    </div>
    
    <!-- Control Panel -->
    <div class="card mb-3">
      <div class="card-body py-2">
        <div class="row g-3 align-items-center">
          <!-- Layout Selection -->
          <div class="col-auto">
            <label class="col-form-label fw-bold">布局:</label>
          </div>
          <div class="col-auto">
            <select class="form-select form-select-sm" v-model="layoutType" @change="updateLayout">
              <option value="force">力导向图 (Force)</option>
              <option value="circular">环形布局 (Circular)</option>
            </select>
          </div>
          
          <!-- Node Limit -->
          <div class="col-auto">
            <label class="col-form-label fw-bold">节点数量:</label>
          </div>
          <div class="col-auto">
            <input type="number" class="form-control form-control-sm" style="width: 80px;" v-model="limit" @change="fetchData">
          </div>
          
          <!-- Node Labels Filter -->
          <div class="col-auto border-start ps-3">
            <span class="fw-bold me-2">显示节点:</span>
            <div class="form-check form-check-inline" v-for="label in allLabels" :key="label">
              <input class="form-check-input" type="checkbox" :value="label" v-model="selectedLabels" @change="updateGraphDisplay">
              <label class="form-check-label">{{ label }}</label>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="flex-grow-1 border bg-white position-relative overflow-hidden" ref="containerRef" style="height: 75vh; min-height: 600px;">
      <div v-if="loading" class="position-absolute top-50 start-50 translate-middle">
        <div class="spinner-border text-primary" role="status"></div>
      </div>
      <div v-if="!loading && stats.nodes === 0" class="position-absolute top-50 start-50 translate-middle text-muted">
        暂无图谱数据，请先去“知识图谱管理”构建图谱。
      </div>
      <svg ref="svgRef" class="w-100 h-100"></svg>
      
      <!-- Debug Info (Temporary) -->
      <div v-if="showDebug" class="position-absolute top-0 start-0 p-2 bg-light opacity-75" style="max-height: 400px; overflow: auto; font-size: 10px; z-index: 1000;">
        <button class="btn btn-sm btn-link p-0 text-danger" @click="showDebug = false">关闭调试信息</button><br>
        Data: Nodes={{ rawData?.nodes?.length }}, Links={{ rawData?.links?.length }}<br>
        Sample Node: {{ rawData?.nodes?.[0] }}<br>
        Sample Link: {{ rawData?.links?.[0] }}
      </div>
      <button v-else class="btn btn-sm btn-light position-absolute top-0 start-0 opacity-50" @click="showDebug = true" style="z-index: 1000; font-size: 10px;">Debug</button>

      <!-- Zoom Controls -->
      <div class="position-absolute bottom-0 end-0 p-3">
        <div class="btn-group-vertical shadow-sm">
            <button class="btn btn-light border" @click="zoomIn" title="放大"><i class="bi bi-plus-lg"></i></button>
            <button class="btn btn-light border" @click="zoomReset" title="重置"><i class="bi bi-arrows-fullscreen"></i></button>
            <button class="btn btn-light border" @click="zoomOut" title="缩小"><i class="bi bi-dash-lg"></i></button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import * as d3 from 'd3'

const containerRef = ref(null)
const svgRef = ref(null)
const loading = ref(false)
const showDebug = ref(false)
const stats = ref({ nodes: 0, links: 0 })

// Controls
const layoutType = ref('force')
const limit = ref(500)
const allLabels = ref([])
const selectedLabels = ref([])

// Data storage
const rawData = ref({ nodes: [], links: [] })
let simulation = null
let zoomBehavior = null

function zoomIn() {
  if (svgRef.value && zoomBehavior) {
    d3.select(svgRef.value).transition().call(zoomBehavior.scaleBy, 1.2)
  }
}

function zoomOut() {
  if (svgRef.value && zoomBehavior) {
    d3.select(svgRef.value).transition().call(zoomBehavior.scaleBy, 0.8)
  }
}

function zoomReset() {
  if (svgRef.value && zoomBehavior) {
     d3.select(svgRef.value).transition().call(zoomBehavior.transform, d3.zoomIdentity)
  }
}

onMounted(() => {
  fetchData()
})

async function fetchData() {
  loading.value = true
  try {
    const res = await axios.get(`/api/kg/graph?limit=${limit.value}`)
    rawData.value = res.data
    
    // Extract unique labels
    const labels = new Set()
    rawData.value.nodes.forEach(n => labels.add(n.label))
    allLabels.value = Array.from(labels)
    
    // Default select all if empty
    if (selectedLabels.value.length === 0) {
      selectedLabels.value = [...allLabels.value]
    }
    
    updateGraphDisplay()
  } catch (e) {
    console.error(e)
    alert("获取图谱数据失败")
  } finally {
    loading.value = false
  }
}

function updateGraphDisplay() {
  // Filter nodes based on selected labels
  const filteredNodes = rawData.value.nodes.filter(n => selectedLabels.value.includes(n.label))
  const nodeIds = new Set(filteredNodes.map(n => n.id))
  
  // Filter links: both source and target must be in filtered nodes
  const filteredLinks = rawData.value.links.filter(l => {
    const sourceId = typeof l.source === 'object' ? l.source.id : l.source
    const targetId = typeof l.target === 'object' ? l.target.id : l.target
    return nodeIds.has(sourceId) && nodeIds.has(targetId)
  })
  
  stats.value = { nodes: filteredNodes.length, links: filteredLinks.length }
  
  // Render
  renderGraph({ nodes: JSON.parse(JSON.stringify(filteredNodes)), links: JSON.parse(JSON.stringify(filteredLinks)) })
}

function updateLayout() {
  // Just re-render with current data
  updateGraphDisplay()
}

function renderGraph(data) {
  const width = containerRef.value.clientWidth
  const height = containerRef.value.clientHeight
  
  // Stop existing simulation
  if (simulation) simulation.stop()
  
  const svg = d3.select(svgRef.value)
  svg.selectAll("*").remove()
  
  const g = svg.append("g")
// Add Zoom behavior
  const zoom = d3.zoom()
      .scaleExtent([0.1, 4])
      .on("zoom", (event) => {
        g.attr("transform", event.transform)
      })
  svg.call(zoom)
  
  // Assign to global variable for buttons
  zoomBehavior = zoom
  
  // Initial center
  svg.call(zoom.transform, d3.zoomIdentity.translate(width / 2, height / 2).scale(0.8))

  // Color scale
  const color = d3.scaleOrdinal(d3.schemeCategory10)
  
  // Ensure we have dimensions
  if (width === 0 || height === 0) {
      console.warn("Container has 0 width or height, visualization might be invisible")
  }
  console.log("Render Graph Data:", data)
  
  // Markers
  svg.append("defs").selectAll("marker")
    .data(["end"])
    .enter().append("marker")
    .attr("id", "arrow")
    .attr("viewBox", "0 -5 10 10")
    .attr("refX", 32) // Adjusted for bigger radius (25 radius + 7 buffer)
    .attr("refY", 0)
    .attr("markerWidth", 6)
    .attr("markerHeight", 6)
    .attr("orient", "auto")
    .append("path")
    .attr("d", "M0,-5L10,0L0,5")
    .attr("fill", "#999")

  // --- Layout Logic ---
  if (layoutType.value === 'force') {
     simulation = d3.forceSimulation(data.nodes)
        .force("link", d3.forceLink(data.links).id(d => d.id).distance(200))
        .force("charge", d3.forceManyBody().strength(-800))
        .force("center", d3.forceCenter(0, 0)) // Center at 0,0 relative to group
        .force("collide", d3.forceCollide(50))
  } else if (layoutType.value === 'circular') {
     // Calculate circular positions around 0,0
     const radius = Math.min(width, height) / 2 - 50
     const angleStep = (2 * Math.PI) / data.nodes.length
     
     data.nodes.forEach((node, i) => {
         node.x = radius * Math.cos(i * angleStep)
         node.y = radius * Math.sin(i * angleStep)
     })
     
     // No simulation needed for static layout, but we can use a dummy one for drag
     simulation = d3.forceSimulation(data.nodes)
        .force("link", d3.forceLink(data.links).id(d => d.id).strength(0)) // No pull
        .stop() // Don't auto tick
  }

  // Links
  const link = g.append("g")
      .selectAll("line")
      .data(data.links)
      .join("line")
      .attr("stroke", "#999")
      .attr("stroke-opacity", 0.6)
      .attr("stroke-width", 2)
      .attr("marker-end", "url(#arrow)")

  const linkLabel = g.append("g")
      .selectAll("text")
      .data(data.links)
      .join("text")
      .text(d => d.type)
      .attr("font-size", 12)
      .attr("fill", "#555")
      .attr("text-anchor", "middle")

  // Nodes
  const node = g.append("g")
      .selectAll("g")
      .data(data.nodes)
      .join("g")
      .call(drag(simulation))

  // Bigger Nodes (Radius 25)
  // Adjust node size based on layout
  const nodeRadius = layoutType.value === 'circular' ? 15 : 25
  const fontSize = layoutType.value === 'circular' ? 10 : 12

  node.append("circle")
      .attr("r", nodeRadius) 
      .attr("fill", d => color(d.label))
      .attr("stroke", "#fff")
      .attr("stroke-width", 3)
      .attr("cursor", "grab")
      
  node.append("title")
      .text(d => `ID: ${d.id}\nLabel: ${d.label}\nProps: ${JSON.stringify(d.properties)}`)

  // Node Labels (Text)
  node.append("text")
      .text(d => d.label === 'Document' ? (d.properties.filename || 'Doc') : d.properties.name)
      .attr("text-anchor", "middle")
      .attr("dy", ".35em")
      .attr("font-size", fontSize)
      .attr("font-weight", "bold")
      .attr("fill", "#000") // Black text for better visibility
      .attr("pointer-events", "none") // Let clicks pass through to circle

  // Tick function
  const ticked = () => {
    // console.log("Ticked", node.data()[0]?.x) // Debug first node position
    link
        .attr("x1", d => d.source.x)
        .attr("y1", d => d.source.y)
        .attr("x2", d => d.target.x)
        .attr("y2", d => d.target.y)

    linkLabel
        .attr("x", d => (d.source.x + d.target.x) / 2)
        .attr("y", d => (d.source.y + d.target.y) / 2)

    node
        .attr("transform", d => `translate(${d.x},${d.y})`)
  }

  // Force initial tick to prevent layout flash or empty state
  // simulation.tick(300) // Optional: pre-calculate layout


  if (layoutType.value === 'force') {
      simulation.on("tick", ticked)
  } else {
      // For static layout, run tick once to set positions
      ticked()
      // Manually update links if nodes are dragged (drag behavior needs update for static)
      simulation.on("tick", ticked) 
  }
}

function drag(simulation) {
  function dragstarted(event) {
    if (layoutType.value === 'force' && !event.active) simulation.alphaTarget(0.3).restart()
    event.subject.fx = event.subject.x
    event.subject.fy = event.subject.y
  }
  
  function dragged(event) {
    event.subject.fx = event.x
    event.subject.fy = event.y
    // Force manual tick for static layouts during drag
    if (layoutType.value !== 'force') simulation.tick() 
  }
  
  function dragended(event) {
    if (layoutType.value === 'force' && !event.active) simulation.alphaTarget(0)
    event.subject.fx = null
    event.subject.fy = null
  }
  
  return d3.drag()
      .on("start", dragstarted)
      .on("drag", dragged)
      .on("end", dragended)
}
</script>
