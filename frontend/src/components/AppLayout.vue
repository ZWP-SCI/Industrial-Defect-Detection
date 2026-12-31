<template>
  <div class="app-layout">
    <aside class="sidebar">
      <div class="brand">
        <span class="glow-node"></span>
        <span class="brand-name">智检 Vision</span>
      </div>
      <div class="glow-line brand-line"></div>
      <nav class="menu">
        <router-link
          v-for="item in menuItems"
          :key="item.path"
          :to="item.path"
          class="menu-item"
          :class="{ active: isActive(item.path) }"
        >
          <span v-if="isActive(item.path)" class="glow-node"></span>
          <el-icon :size="18">
            <component :is="item.icon" />
          </el-icon>
          <span class="menu-label">{{ item.label }}</span>
        </router-link>
      </nav>
      <div class="sidebar-footer">
        <span class="glow-node"></span>
        <span>PatchCore · CPU 推理</span>
      </div>
    </aside>
    <main class="content">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'
import {
  Camera,
  Clock,
  HomeFilled,
  Setting,
  TrendCharts,
  View,
} from '@element-plus/icons-vue'

const route = useRoute()

const menuItems = [
  { path: '/', label: '系统首页', icon: HomeFilled },
  { path: '/detect', label: '智能检测', icon: Camera },
  { path: '/visualization', label: '可视化分析', icon: View },
  { path: '/history', label: '检测历史', icon: Clock },
  { path: '/performance', label: '性能分析', icon: TrendCharts },
  { path: '/settings', label: '系统设置', icon: Setting },
]

function isActive(path: string) {
  if (path === '/') {
    return route.path === '/'
  }
  return route.path.startsWith(path)
}
</script>

<style scoped lang="scss">
@use '@/styles/variables' as *;

.app-layout {
  display: flex;
  height: 100%;
}

.sidebar {
  width: $sidebar-width;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: #181b26;
  border-right: 1px solid $border-panel;
  padding: 20px 12px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 8px 14px;
}

.brand-name {
  font-size: 17px;
  font-weight: 600;
  letter-spacing: 1px;
  background: linear-gradient(90deg, $accent, $accent-partner);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.brand-line {
  margin: 0 8px 16px;
}

.menu {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 11px 12px;
  border-radius: $radius-card;
  color: $text-secondary;
  text-decoration: none;
  transition: color 0.25s ease, background 0.25s ease;

  .menu-label {
    font-size: 14px;
  }

  &:hover {
    color: $text-primary;
    background: rgba(54, 207, 201, 0.08);
  }

  &.active {
    color: $accent;
    background: rgba(54, 207, 201, 0.12);
    box-shadow: inset 0 0 0 1px rgba(54, 207, 201, 0.25);
  }
}

.sidebar-footer {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 8px 0;
  border-top: 1px solid $border-panel;
  color: $text-secondary;
  font-size: 12px;
}

.content {
  flex: 1;
  padding: $gap-section;
  overflow-y: auto;
  min-width: 0;
}
</style>