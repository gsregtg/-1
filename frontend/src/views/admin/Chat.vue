<template>
  <div class="h-100 d-flex flex-column">
    <h2>知识问答测试</h2>
    <!-- Use explicit height calc to ensure it fits in viewport minus header/padding -->
    <!-- Layout padding is p-4 (1.5rem * 2 = ~48px) + Navbar (~56px) + h2 margin (~40px) -->
    <!-- A safe bet is calc(100vh - 160px) to force internal scrolling -->
    <div class="flex-grow-1" style="height: calc(100vh - 160px); min-height: 400px;">
      <ChatInterface />
    </div>
  </div>
</template>

<script setup>
import ChatInterface from '../../components/ChatInterface.vue'
</script>
