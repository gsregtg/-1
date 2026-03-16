import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

import Login from '../views/Login.vue'
import Register from '../views/Register.vue'
import AdminLayout from '../views/admin/Layout.vue'
import UserLayout from '../views/user/Layout.vue'

// Admin Views
import AdminHome from '../views/admin/Home.vue'
import DocMgmt from '../views/admin/DocMgmt.vue'
import KGMgmt from '../views/admin/KGMgmt.vue'
import KGVis from '../views/admin/KGVis.vue'
import AdminChat from '../views/admin/Chat.vue'
import AdminProfile from '../views/admin/Profile.vue'
import UserMgmt from '../views/admin/UserMgmt.vue'

// User Views
import UserChat from '../views/user/Chat.vue'
import UserProfile from '../views/user/Profile.vue'
import UserHome from '../views/user/Home.vue'

const routes = [
  { path: '/', redirect: '/login' },
  { path: '/login', component: Login },
  { path: '/register', component: Register },
  
  // Admin Routes
  { 
    path: '/admin', 
    component: AdminLayout,
    meta: { requiresAuth: true, role: 'admin' },
    children: [
      { path: 'dashboard', component: AdminHome },
      { path: 'docs', component: DocMgmt },
      { path: 'kg', component: KGMgmt },
      { path: 'vis', component: KGVis },
      { path: 'chat', component: AdminChat },
      { path: 'profile', component: AdminProfile },
      { path: 'users', component: UserMgmt },
      { path: '', redirect: '/admin/dashboard' }
    ]
  },
  
  // User Routes
  { 
    path: '/user', 
    component: UserLayout,
    meta: { requiresAuth: true, role: 'user' },
    children: [
      { path: 'home', component: UserHome },
      { path: 'chat', component: UserChat },
      { path: 'profile', component: UserProfile },
      { path: '', redirect: '/user/home' }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()
  const isAuthenticated = authStore.isAuthenticated
  const userRole = authStore.user?.role
  
  if (to.meta.requiresAuth) {
    if (!isAuthenticated) {
      next('/login')
    } else {
      if (to.meta.role && to.meta.role !== userRole) {
        // Redirect to appropriate dashboard if wrong role
        if (userRole === 'admin') next('/admin/dashboard')
        else next('/user/home')
      } else {
        next()
      }
    }
  } else {
    // If logged in and trying to access login/register
    if (isAuthenticated && (to.path === '/login' || to.path === '/register')) {
      if (userRole === 'admin') next('/admin/dashboard')
      else next('/user/home')
    } else {
      next()
    }
  }
})

export default router
