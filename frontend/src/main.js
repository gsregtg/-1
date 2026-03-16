import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import axios from 'axios'

import 'bootstrap/dist/css/bootstrap.min.css'
import 'bootstrap'
import 'bootstrap-icons/font/bootstrap-icons.css'

// Axios defaults
// We keep it empty to use Vite proxy. 
// If Vite proxy is working, /api will go to localhost:5001.
// If not, we might need http://localhost:5001.
// But setting it to http://localhost:5001 means we rely on CORS.
// Since Flask-CORS is on, let's enforce it to be sure.
axios.defaults.baseURL = 'http://localhost:5001'

// Add interceptor to add token
axios.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')
