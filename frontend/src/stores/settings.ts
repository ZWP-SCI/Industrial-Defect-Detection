import { ref } from 'vue'
import { defineStore } from 'pinia'
import { getSettings } from '@/api/settings'
import type { SystemSettingsResponse } from '@/types/api'

export const useSettingsStore = defineStore('settings', () => {
  const settings = ref<SystemSettingsResponse | null>(null)
  const loaded = ref(false)

  async function load() {
    settings.value = await getSettings()
    loaded.value = true
  }

  return { settings, loaded, load }
})