import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'dashboard',
      component: () => import('@/views/DashboardView.vue'),
      meta: { title: '系统首页' },
    },
    {
      path: '/detect',
      name: 'detect',
      component: () => import('@/views/DetectView.vue'),
      meta: { title: '智能检测' },
    },
    {
      path: '/visualization/:recordId?',
      name: 'visualization',
      component: () => import('@/views/VisualizationView.vue'),
      meta: { title: '可视化分析' },
    },
    {
      path: '/history',
      name: 'history',
      component: () => import('@/views/HistoryView.vue'),
      meta: { title: '检测历史' },
    },
    {
      path: '/performance',
      name: 'performance',
      component: () => import('@/views/PerformanceView.vue'),
      meta: { title: '性能分析' },
    },
    {
      path: '/settings',
      name: 'settings',
      component: () => import('@/views/SettingsView.vue'),
      meta: { title: '模型管理' },
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('@/views/NotFoundView.vue'),
      meta: { title: '页面不存在' },
    },
  ],
})

router.afterEach((to) => {
  const title = to.meta.title as string | undefined
  document.title = title ? `${title} · 智检 Vision` : '智检 Vision'
})

export default router