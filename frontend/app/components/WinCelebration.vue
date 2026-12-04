<script setup lang="ts">
import type { GameView } from '~/stores/game'
import type { AttackMeta } from '~/utils/attacks'

const props = defineProps<{
  open: boolean
  game: GameView | null
  attack?: AttackMeta | null
}>()

const emit = defineEmits<{
  close: []
  playAgain: []
}>()

const audio = useAudio()
const dialogRef = ref<HTMLDialogElement | null>(null)
const canvasRef = ref<HTMLCanvasElement | null>(null)
let animFrameId: number | null = null

const speedBonus = computed(() => {
  if (!props.game) return 0
  return Math.max(0, props.game.max - props.game.used) * 10
})

const multiplierLabel = computed(() => {
  const diff = props.game?.difficulty
  if (diff === 'hard') return '2.0x (Hard)'
  if (diff === 'medium') return '1.5x (Medium)'
  return '1.0x (Easy)'
})

function stopConfetti() {
  if (animFrameId !== null) {
    cancelAnimationFrame(animFrameId)
    animFrameId = null
  }
  const canvas = canvasRef.value
  if (canvas) {
    const ctx = canvas.getContext('2d')
    ctx?.clearRect(0, 0, canvas.width, canvas.height)
  }
}

function startConfetti() {
  if (!import.meta.client) return
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const canvas = canvasRef.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  canvas.width = window.innerWidth
  canvas.height = window.innerHeight

  const colors = ['#fbbf24', '#f59e0b', '#10b981', '#a855f7', '#fef08a', '#f87171']
  const particles = Array.from({ length: 100 }, () => ({
    x: Math.random() * canvas.width,
    y: -20 - Math.random() * canvas.height * 0.35,
    vx: (Math.random() - 0.5) * 4.2,
    vy: 2.2 + Math.random() * 4.2,
    size: 5 + Math.floor(Math.random() * 6),
    color: colors[Math.floor(Math.random() * colors.length)]!,
  }))

  let frames = 0
  const tick = () => {
    frames += 1
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    let active = false
    for (const p of particles) {
      p.x += p.vx
      p.y += p.vy
      p.vy += 0.04
      if (p.y < canvas.height + 30) {
        active = true
      }
      ctx.fillStyle = p.color
      ctx.globalAlpha = Math.max(0, 1 - frames / 220)
      ctx.fillRect(Math.round(p.x), Math.round(p.y), p.size, p.size)
    }
    if (active && frames < 220) {
      animFrameId = requestAnimationFrame(tick)
    } else {
      stopConfetti()
    }
  }
  stopConfetti()
  animFrameId = requestAnimationFrame(tick)
}

watch(
  () => props.open,
  (isOpen) => {
    const dlg = dialogRef.value
    if (!dlg) return
    if (isOpen && !dlg.open) {
      dlg.showModal()
      startConfetti()
      audio.playVictory()
    } else if (!isOpen && dlg.open) {
      dlg.close()
    }
  },
)

function onNativeClose() {
  if (dialogRef.value) {
    dialogRef.value.returnValue = ''
  }
  stopConfetti()
  emit('close')
}

function closeModal() {
  dialogRef.value?.close()
}

function handlePlayAgain() {
  closeModal()
  emit('playAgain')
}

onBeforeUnmount(() => {
  stopConfetti()
})
</script>

<template>
  <dialog
    ref="dialogRef"
    class="win-dialog"
    aria-labelledby="win-title"
    closedby="any"
    @close="onNativeClose"
  >
    <canvas ref="canvasRef" class="confetti-canvas" aria-hidden="true" />
    <div class="win-inner stack">
      <div>
        <span class="pill pill-warn font-pixel" style="font-size: 0.65rem">
          THE SEAL IS BROKEN!
        </span>
      </div>

      <div style="display: flex; justify-content: center">
        <svg
          width="88"
          height="78"
          viewBox="0 0 16 14"
          shape-rendering="crispEdges"
          aria-hidden="true"
        >
          <rect x="2" y="1" width="12" height="3" fill="#78350f" />
          <rect x="3" y="2" width="10" height="1" fill="#fbbf24" />
          <rect x="4" y="4" width="8" height="2" fill="#fef08a" />
          <rect x="5" y="3" width="6" height="2" fill="#fde047" />
          <rect x="2" y="6" width="12" height="7" fill="#92400e" />
          <rect x="2" y="6" width="12" height="1" fill="#fbbf24" />
          <rect x="7" y="7" width="2" height="3" fill="#fef08a" />
        </svg>
      </div>

      <h1 id="win-title" class="font-medieval" style="margin: 0; font-size: 1.75rem; color: #fef3c7">
        Victory, Adventurer!
      </h1>
      <p class="muted" style="margin: 0">
        Thou hast slain <strong>{{ game?.enemy_name || 'the Boss' }}</strong> and named
        <strong style="color: #6ee7b7">{{ game?.answer }}</strong>
        in <strong>{{ game?.used }}</strong> of {{ game?.max }} turn(s).
      </p>

      <div v-if="attack" class="pill pill-arcane" style="margin-inline: auto">
        Shattered by {{ attack.banner }} — {{ attack.reason }}
      </div>

      <div class="stats-grid" style="text-align: left">
        <div class="stat-box">
          <div class="muted" style="font-size: 0.78rem">Swiftness Bonus</div>
          <div class="stat-value" style="color: #fbbf24">+{{ speedBonus }}</div>
        </div>
        <div class="stat-box">
          <div class="muted" style="font-size: 0.78rem">Boss Multiplier</div>
          <div class="stat-value" style="color: #d8b4fe">{{ multiplierLabel }}</div>
        </div>
        <div class="stat-box">
          <div class="muted" style="font-size: 0.78rem">Glory Earned</div>
          <div class="stat-value" style="color: #6ee7b7">+{{ game?.score ?? 0 }}</div>
        </div>
        <div class="stat-box">
          <div class="muted" style="font-size: 0.78rem">Gold Looted</div>
          <div class="stat-value" style="color: #fde047">+{{ game?.gold_earned ?? 0 }}</div>
        </div>
      </div>

      <div class="row" style="justify-content: center; margin-top: 0.5rem">
        <button
          type="button"
          class="btn btn-accent"
          autofocus
          @click="handlePlayAgain"
        >
          New Quest
        </button>
        <NuxtLink to="/shop" class="btn btn-primary" @click="closeModal">
          Visit Shop
        </NuxtLink>
        <NuxtLink to="/leaderboard" class="btn btn-ghost" @click="closeModal">
          Champions
        </NuxtLink>
        <button type="button" class="btn btn-ghost" @click="closeModal">
          Close
        </button>
      </div>
    </div>
  </dialog>
</template>
