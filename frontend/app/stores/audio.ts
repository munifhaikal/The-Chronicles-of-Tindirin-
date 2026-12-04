import { defineStore } from 'pinia'

const STORAGE_MUTED_KEY = 'cot_audio_muted'
const STORAGE_VOLUME_KEY = 'cot_audio_volume'

export const useAudioStore = defineStore('audio', () => {
  const muted = ref(false)
  const volume = ref(0.55)
  const hydrated = ref(false)

  function hydrate() {
    if (hydrated.value || !import.meta.client) return
    hydrated.value = true
    try {
      const m = localStorage.getItem(STORAGE_MUTED_KEY)
      if (m !== null) muted.value = m === 'true'
      const v = localStorage.getItem(STORAGE_VOLUME_KEY)
      if (v !== null) {
        const parsed = Number.parseFloat(v)
        if (!Number.isNaN(parsed)) {
          volume.value = Math.max(0, Math.min(1, parsed))
        }
      }
    } catch {
      // Ignore storage errors in locked-down browsers
    }
  }

  function persist() {
    if (!import.meta.client) return
    try {
      localStorage.setItem(STORAGE_MUTED_KEY, String(muted.value))
      localStorage.setItem(STORAGE_VOLUME_KEY, String(volume.value))
    } catch {
      // Ignore storage errors
    }
  }

  function toggleMute() {
    hydrate()
    muted.value = !muted.value
    persist()
  }

  function setVolume(val: number) {
    hydrate()
    const clamped = Math.max(0, Math.min(1, Number(val) || 0))
    volume.value = clamped
    if (clamped > 0 && muted.value) {
      muted.value = false
    }
    persist()
  }

  const effectiveVolume = computed(() => {
    hydrate()
    return muted.value ? 0 : volume.value
  })

  return {
    muted,
    volume,
    effectiveVolume,
    hydrate,
    toggleMute,
    setVolume,
  }
})
