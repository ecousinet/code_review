import { createRouter, createWebHistory } from 'vue-router'

import BankingView from '../views/BankingView.vue'
import DashboardView from '../views/DashboardView.vue'
import DocumentDetailView from '../views/DocumentDetailView.vue'
import KycView from '../views/KycView.vue'
import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'
import { useAuthStore } from '../stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/dashboard' },
    { path: '/login', component: LoginView, meta: { public: true } },
    { path: '/register', component: RegisterView, meta: { public: true } },
    { path: '/dashboard', component: DashboardView },
    { path: '/kyc', component: KycView },
    { path: '/kyc/documents/:id', component: DocumentDetailView },
    { path: '/banking', component: BankingView },
  ],
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (!to.meta.public && !auth.isAuthenticated) return '/login'
  if (to.meta.public && auth.isAuthenticated) return '/dashboard'
})

export default router
