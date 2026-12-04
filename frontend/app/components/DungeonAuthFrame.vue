<template>
  <main class="dungeon-auth-shell" :class="{ 'stage-paused': scenePaused }">
    <!-- High-Detail 320x180 Pixel-Art Dungeon Fortress Gate Backdrop -->
    <svg
      class="dungeon-auth-bg"
      viewBox="0 0 320 180"
      preserveAspectRatio="xMidYMid slice"
      shape-rendering="crispEdges"
      aria-hidden="true"
    >
      <!-- Stone Fortress Wall Courses -->
      <rect x="0" y="0" width="320" height="180" fill="#100c10" />
      <rect x="0" y="24" width="320" height="1" fill="#070507" />
      <rect x="0" y="48" width="320" height="1" fill="#070507" />
      <rect x="0" y="72" width="320" height="1" fill="#070507" />
      <rect x="0" y="96" width="320" height="1" fill="#070507" />
      <rect x="0" y="120" width="320" height="1" fill="#070507" />
      <rect x="0" y="144" width="320" height="1" fill="#070507" />

      <rect x="14" y="6" width="32" height="14" fill="#1a1319" />
      <rect x="272" y="8" width="34" height="12" fill="#1a1319" />
      <rect x="8" y="54" width="36" height="14" fill="#181217" />
      <rect x="276" y="56" width="34" height="12" fill="#181217" />
      <rect x="18" y="102" width="30" height="14" fill="#1b141a" />
      <rect x="270" y="102" width="32" height="14" fill="#1b141a" />

      <!-- Hanging Moss & Iron Chains -->
      <rect x="4" y="25" width="9" height="14" fill="#1a3728" />
      <rect x="307" y="49" width="9" height="16" fill="#1a3728" />
      <rect x="64" y="0" width="2" height="36" fill="#52525b" />
      <rect x="254" y="0" width="2" height="36" fill="#52525b" />

      <!-- Central Castle Gate Archway & Portcullis -->
      <rect x="82" y="12" width="156" height="168" fill="#231b21" />
      <rect x="78" y="10" width="12" height="170" fill="#32272f" />
      <rect x="230" y="10" width="12" height="170" fill="#32272f" />
      <rect x="92" y="22" width="136" height="158" fill="#0c0a14" />

      <!-- Moon & Stars visible above Gate -->
      <rect x="196" y="28" width="12" height="12" fill="#fef08a" />
      <rect x="200" y="28" width="8" height="8" fill="#0c0a14" />
      <rect x="108" y="30" width="2" height="2" fill="#f8fafc" />
      <rect x="132" y="38" width="1" height="1" fill="#e2e8f0" />
      <rect x="158" y="29" width="2" height="2" fill="#cbd5e1" />

      <!-- Iron Portcullis Gate Bars -->
      <rect x="108" y="22" width="3" height="60" fill="#3f3f46" />
      <rect x="128" y="22" width="3" height="60" fill="#3f3f46" />
      <rect x="148" y="22" width="3" height="60" fill="#3f3f46" />
      <rect x="168" y="22" width="3" height="60" fill="#3f3f46" />
      <rect x="188" y="22" width="3" height="60" fill="#3f3f46" />
      <rect x="208" y="22" width="3" height="60" fill="#3f3f46" />
      <rect x="92" y="42" width="136" height="3" fill="#3f3f46" />
      <rect x="92" y="64" width="136" height="3" fill="#3f3f46" />

      <!-- Twin Iron Wall Torches -->
      <g class="torch-flame">
        <rect x="52" y="38" width="4" height="5" fill="#fef08a" />
        <rect x="50" y="42" width="8" height="6" fill="#f59e0b" />
      </g>
      <rect x="53" y="48" width="2" height="14" fill="#78350f" />
      <rect x="50" y="60" width="8" height="3" fill="#52525b" />

      <g class="torch-flame">
        <rect x="264" y="38" width="4" height="5" fill="#fef08a" />
        <rect x="262" y="42" width="8" height="6" fill="#f59e0b" />
      </g>
      <rect x="265" y="48" width="2" height="14" fill="#78350f" />
      <rect x="262" y="60" width="8" height="3" fill="#52525b" />
    </svg>

    <canvas ref="emberCanvas" class="stage-canvas" aria-hidden="true" />

    <div class="dungeon-auth-content stack" style="gap: 0.75rem">
      <div class="between">
        <div class="row" style="gap: 0.55rem">
          <svg
            width="28"
            height="30"
            viewBox="0 0 32 36"
            shape-rendering="crispEdges"
            aria-hidden="true"
          >
            <rect x="11" y="1" width="8" height="2" fill="#ef4444" />
            <rect x="10" y="4" width="12" height="8" fill="#94a3b8" />
            <rect x="12" y="8" width="8" height="3" fill="#1e293b" />
            <rect x="10" y="14" width="12" height="10" fill="#64748b" />
            <rect x="22" y="14" width="7" height="10" fill="#b45309" />
          </svg>
          <span class="font-medieval" style="font-weight: 800; color: #fbbf24">
            The Oracle's Twenty
          </span>
        </div>

        <button
          type="button"
          class="btn btn-ghost"
          style="padding: 0.3rem 0.65rem; font-size: 0.76rem"
          @click="togglePause"
        >
          {{ scenePaused ? 'Play Scene' : 'Pause Scene' }}
        </button>
      </div>

      <section class="dungeon-auth-card stack">
        <slot />
      </section>
    </div>
  </main>
</template>

<script setup lang="ts">
const scenePaused = ref(false)
const emberCanvas = ref<HTMLCanvasElement | null>(null)
let rafId: number | null = null

function togglePause() {
  scenePaused.value = !scenePaused.value
  if (scenePaused.value) {
    if (rafId !== null) {
      cancelAnimationFrame(rafId)
      rafId = null
    }
  } else {
    startEmbers()
  }
}

function startEmbers() {
  if (!import.meta.client || scenePaused.value) return
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const canvas = emberCanvas.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  canvas.width = window.innerWidth
  canvas.height = window.innerHeight

  const embers = Array.from({ length: 24 }, () => ({
    x: Math.random() * canvas.width,
    y: Math.random() * canvas.height,
    vy: 0.25 + Math.random() * 0.45,
    vx: (Math.random() - 0.5) * 0.25,
    size: 2 + Math.floor(Math.random() * 2),
    alpha: 0.22 + Math.random() * 0.45,
  }))

  const tick = () => {
    if (scenePaused.value) return
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    for (const e of embers) {
      e.y -= e.vy
      e.x += e.vx
      if (e.y < -4) {
        e.y = canvas.height + 4
        e.x = Math.random() * canvas.width
      }
      ctx.fillStyle = `rgba(251, 191, 36, ${e.alpha})`
      ctx.fillRect(Math.round(e.x), Math.round(e.y), e.size, e.size)
    }
    rafId = requestAnimationFrame(tick)
  }
  if (rafId !== null) cancelAnimationFrame(rafId)
  rafId = requestAnimationFrame(tick)
}

onMounted(() => {
  startEmbers()
})

onBeforeUnmount(() => {
  if (rafId !== null) cancelAnimationFrame(rafId)
})
</script>
