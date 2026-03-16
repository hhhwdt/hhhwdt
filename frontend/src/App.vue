<template>
  <main class="container">
    <h1>Java + Vue 应用</h1>
    <p>后端响应：</p>
    <pre>{{ message }}</pre>
    <button @click="loadGreeting">重新请求</button>
  </main>
</template>

<script setup>
import { onMounted, ref } from 'vue'

const message = ref('加载中...')

const loadGreeting = async () => {
  try {
    const response = await fetch('http://localhost:8080/api/greeting')
    const data = await response.json()
    message.value = data.message
  } catch (error) {
    message.value = '请求失败，请确认 Java 后端已启动。'
  }
}

onMounted(loadGreeting)
</script>

<style scoped>
.container {
  font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  max-width: 720px;
  margin: 60px auto;
  text-align: center;
}

pre {
  background: #f4f4f4;
  border-radius: 8px;
  padding: 12px;
}

button {
  margin-top: 12px;
  padding: 8px 14px;
  border-radius: 6px;
  border: 1px solid #ddd;
  cursor: pointer;
}
</style>
