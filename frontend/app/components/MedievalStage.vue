<script setup lang="ts">
import type { Difficulty } from '~/stores/game'
import type { AttackMeta } from '~/utils/attacks'
import { getRealm, type BiomeId, type EnemyKind } from '~/utils/realms'

export type OracleMood =
  | 'idle'
  | 'thinking'
  | 'yes'
  | 'no'
  | 'sometimes'
  | 'unsure'
  | 'hint'
  | 'won'
  | 'lost'

const KNOWN_BOSS_SPRITES = new Set<string>([
  'skeleton',
  'shaman',
  'guardian',
  'goblin',
  'dire_wolf',
  'treant',
  'siren',
  'frost_serpent',
  'kraken',
  'cursed_knight',
  'warlock',
  'shadow_king',
  'frost_imp',
  'ice_yeti',
  'glacier_wyrm',
  'scorpion',
  'mummy',
  'sphinx',
  'ember_mage',
  'dragon',
  'devil',
])

const props = withDefaults(
  defineProps<{
    biome?: BiomeId
    category: string
    categoryRevealed?: boolean
    difficulty?: Difficulty
    enemy?: EnemyKind
    enemyName?: string
    status: 'playing' | 'won' | 'lost'
    used: number
    max: number
    answer: string | null
    playerTag: string
    armorId?: string
    swordId?: string
    petId?: string
    mood: OracleMood
    speech: string
    speechKey: string | number
    busy: boolean
    attack?: AttackMeta | null
    attackSeq?: number
    closeness?: number | null
    activeBuffs?: Record<string, boolean>
  }>(),
  {
    biome: 'dungeon',
    categoryRevealed: false,
    difficulty: 'easy',
    enemy: 'skeleton',
    enemyName: 'Crypt Skeleton',
    armorId: 'iron_plate',
    swordId: 'steel_broadsword',
    petId: 'none',
    attack: null,
    attackSeq: 0,
    closeness: null,
    activeBuffs: () => ({}),
  },
)

defineEmits<{
  newGame: []
}>()

const audio = useAudio()
const scenePaused = ref(false)
const hitStopActive = ref(false)
const playingAttack = ref(false)
const heroAttacking = ref(false)
const bossAttacking = ref(false)
const heroHit = ref(false)
const mageHit = ref(false)
const buffPulse = ref(false)
const crackingGem = ref<number | null>(null)
const trauma = ref(0)
const shakeStyle = ref<{ transform?: string }>({})
const emberCanvas = ref<HTMLCanvasElement | null>(null)

let rafId: number | null = null
let shakeRafId: number | null = null
let attackTimer: ReturnType<typeof setTimeout> | null = null
let shakeTimer: ReturnType<typeof setTimeout> | null = null
let hitStopTimer: ReturnType<typeof setTimeout> | null = null
let crackTimer: ReturnType<typeof setTimeout> | null = null
let buffTimer: ReturnType<typeof setTimeout> | null = null
let lastShakeTime = 0

interface Spark {
  x: number
  y: number
  vx: number
  vy: number
  size: number
  alpha: number
  rgb: string
  burst: boolean
}

const particles: Spark[] = []

const realm = computed(() => getRealm(props.biome))

const bossSheetUrl = computed(() => {
  const key = props.enemy && KNOWN_BOSS_SPRITES.has(props.enemy) ? props.enemy : 'skeleton'
  return `/sprites/bosses/${key}.png`
})

const hasActiveBuff = computed(
  () => buffPulse.value || Object.values(props.activeBuffs || {}).some(Boolean),
)

const displayedCategory = computed(() =>
  props.categoryRevealed || props.status !== 'playing'
    ? props.category.toUpperCase()
    : 'UNKNOWN',
)

const difficultyLabel = computed(() => {
  if (props.difficulty === 'hard') return 'Hard'
  if (props.difficulty === 'medium') return 'Medium'
  return 'Easy'
})

const bossPxSize = computed(() => {
  if (props.difficulty === 'hard') {
    return props.enemy === 'devil' ? 264 : 240
  }
  if (props.difficulty === 'medium') return 192
  return 144
})

const bossAuraFilter = computed(() => {
  if (props.difficulty === 'hard') return 'drop-shadow(0 0 14px rgba(244, 63, 94, 0.55))'
  if (props.difficulty === 'medium') return 'drop-shadow(0 0 8px rgba(245, 158, 11, 0.35))'
  return 'none'
})

const projectileClass = computed(() => {
  const atk = props.attack
  if (!atk) return ''
  if (atk.direction === 'mage-to-hero') {
    if (atk.kind === 'catapult') return 'attack-boss-arc'
    if (atk.kind === 'sword') return 'attack-boss-slash'
    return 'attack-boss-bolt'
  }
  return `attack-${atk.kind}`
})

const statusBadge = computed(() => {
  if (props.status === 'won') return 'Victory!'
  if (props.status === 'lost') return 'Defeated'
  return 'Quest Active'
})

const oracleClass = computed(
  () =>
    `sprite-oracle-${
      props.mood === 'idle' || props.mood === 'sometimes' || props.mood === 'unsure'
        ? 'idle'
        : props.mood
    }`,
)

const bubbleClass = computed(() => {
  if (props.mood === 'yes') return 'mood-yes'
  if (props.mood === 'no' || props.mood === 'lost') return 'mood-no'
  if (props.mood === 'hint' || props.mood === 'thinking') return 'mood-hint'
  if (props.mood === 'won') return 'mood-won'
  return ''
})

function effectiveCloseness(meta: AttackMeta | null | undefined): number {
  const raw = meta?.closeness ?? props.closeness ?? 50
  return Math.max(0, Math.min(100, raw))
}

const attackDurationMs = computed(() => {
  const score = effectiveCloseness(props.attack)
  // Closer questions launch noticeably faster, sharper projectiles (920ms -> 540ms)
  return Math.round(920 - (score / 100) * 380)
})

function triggerTrauma(amount: number) {
  if (!import.meta.client || scenePaused.value) return
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  trauma.value = Math.min(1, Math.max(trauma.value, amount))
  if (shakeRafId !== null) return
  lastShakeTime = performance.now()
  const step = (now: number) => {
    const dt = Math.min(0.05, (now - lastShakeTime) / 1000)
    lastShakeTime = now
    trauma.value = Math.max(0, trauma.value - dt * 2.4)
    if (trauma.value <= 0.01) {
      trauma.value = 0
      shakeStyle.value = {}
      shakeRafId = null
      return
    }
    const power = trauma.value * trauma.value
    const ox = (Math.random() * 2 - 1) * 11 * power
    const oy = (Math.random() * 2 - 1) * 8 * power
    const rot = (Math.random() * 2 - 1) * 1.4 * power
    shakeStyle.value = {
      transform: `translate3d(${ox.toFixed(1)}px, ${oy.toFixed(1)}px, 0) rotate(${rot.toFixed(2)}deg)`,
    }
    shakeRafId = requestAnimationFrame(step)
  }
  shakeRafId = requestAnimationFrame(step)
}

function burstParticles(rgb: string, fromBossSide: boolean, closeness = 50) {
  if (!import.meta.client || scenePaused.value) return
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const canvas = emberCanvas.value
  if (!canvas) return
  const cx = fromBossSide ? canvas.width * 0.22 : canvas.width * 0.78
  const cy = canvas.height * 0.56
  const count = Math.round(22 + (Math.max(0, Math.min(100, closeness)) / 100) * 34)
  const maxSpeed = 3.2 + (closeness / 100) * 2.8
  for (let i = 0; i < count; i += 1) {
    const angle = Math.random() * Math.PI * 2
    const speed = 1.4 + Math.random() * maxSpeed
    particles.push({
      x: cx,
      y: cy,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed - 0.9,
      size: 3 + Math.floor(Math.random() * 4),
      alpha: 1,
      rgb,
      burst: true,
    })
  }
}

watch(
  () => props.used,
  (nextUsed, prevUsed) => {
    if (typeof prevUsed === 'number' && nextUsed > prevUsed && prevUsed >= 0) {
      crackingGem.value = nextUsed
      audio.playCrystalCrack()
      if (crackTimer) clearTimeout(crackTimer)
      crackTimer = setTimeout(() => {
        crackingGem.value = null
      }, 420)
    }
  },
)

watch(
  () => Object.keys(props.activeBuffs || {}).filter((k) => props.activeBuffs?.[k]).length,
  (nextCount, prevCount) => {
    if (typeof prevCount === 'number' && nextCount > prevCount) {
      buffPulse.value = true
      burstParticles('251, 191, 36', true, 75)
      if (buffTimer) clearTimeout(buffTimer)
      buffTimer = setTimeout(() => {
        buffPulse.value = false
      }, 900)
    }
  },
)

watch(
  () => props.attackSeq,
  (seq) => {
    if (!seq || !props.attack) return
    if (attackTimer) clearTimeout(attackTimer)
    if (shakeTimer) clearTimeout(shakeTimer)
    if (hitStopTimer) clearTimeout(hitStopTimer)

    const meta = props.attack
    const score = effectiveCloseness(meta)
    const durMs = attackDurationMs.value

    playingAttack.value = true
    heroAttacking.value = meta.direction === 'hero-to-mage'
    bossAttacking.value = meta.direction === 'mage-to-hero'
    heroHit.value = false
    mageHit.value = false
    hitStopActive.value = false

    if (meta.direction === 'hero-to-mage') {
      audio.playPlayerFinisher(meta.kind, score)
    } else {
      audio.playBossAttack(meta.vfx, score)
    }

    const impactDelay = meta.kind === 'lightning'
      ? Math.round(durMs * 0.34)
      : Math.round(durMs * 0.72)

    shakeTimer = setTimeout(() => {
      const targetTrauma = 0.28 + (score / 100) * 0.68
      triggerTrauma(targetTrauma)

      if (meta.direction === 'mage-to-hero') {
        heroHit.value = true
      } else {
        mageHit.value = true
      }

      burstParticles(meta.rgb, meta.direction === 'mage-to-hero', score)

      // Brief hitstop scaled by closeness (45ms..105ms) for visceral crunch
      const reduced =
        import.meta.client &&
        window.matchMedia('(prefers-reduced-motion: reduce)').matches
      if (!reduced) {
        hitStopActive.value = true
        const hitStopMs = Math.round(45 + (score / 100) * 60)
        hitStopTimer = setTimeout(() => {
          hitStopActive.value = false
        }, hitStopMs)
      }

      setTimeout(() => {
        heroHit.value = false
        mageHit.value = false
      }, 360)
    }, impactDelay)

    attackTimer = setTimeout(() => {
      playingAttack.value = false
      heroAttacking.value = false
      bossAttacking.value = false
    }, Math.max(900, durMs + 260))
  },
)

function togglePause() {
  scenePaused.value = !scenePaused.value
  if (scenePaused.value) {
    stopEmbers()
  } else {
    startEmbers()
  }
}

function stopEmbers() {
  if (rafId !== null) {
    cancelAnimationFrame(rafId)
    rafId = null
  }
}

function startEmbers() {
  if (!import.meta.client || scenePaused.value) return
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const canvas = emberCanvas.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const resize = () => {
    canvas.width = canvas.offsetWidth || 640
    canvas.height = canvas.offsetHeight || 340
  }
  resize()

  if (particles.length === 0) {
    const isSnow = props.biome === 'snowy_field'
    const isDesert = props.biome === 'desert'
    const isTindirin = props.biome === 'tindirin'
    for (let i = 0; i < 28; i += 1) {
      particles.push({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        vy: isSnow
          ? 0.45 + Math.random() * 0.65
          : isTindirin
            ? -(0.55 + Math.random() * 0.75)
            : isDesert
              ? (Math.random() - 0.5) * 0.25
              : -(0.22 + Math.random() * 0.42),
        vx: isDesert
          ? -(0.85 + Math.random() * 0.95)
          : (Math.random() - 0.5) * 0.32,
        size: isSnow ? 2 + Math.floor(Math.random() * 3) : 2 + Math.floor(Math.random() * 2),
        alpha: 0.28 + Math.random() * 0.52,
        rgb: '251, 191, 36',
        burst: false,
      })
    }
  }

  const tick = () => {
    if (scenePaused.value) return
    if (
      canvas.width !== canvas.offsetWidth &&
      canvas.offsetWidth > 0 &&
      canvas.offsetHeight > 0
    ) {
      resize()
    }
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    const ambientColor =
      props.biome === 'snowy_field'
        ? '219, 242, 255'
        : props.biome === 'forest'
          ? '52, 211, 153'
          : props.biome === 'lake'
            ? '103, 232, 249'
            : props.biome === 'castle'
              ? '192, 132, 252'
              : props.biome === 'desert'
                ? '251, 191, 36'
                : props.biome === 'tindirin'
                  ? '251, 113, 45'
                  : '251, 191, 36'

    for (let i = particles.length - 1; i >= 0; i -= 1) {
      const p = particles[i]!
      p.x += p.vx
      p.y += p.vy
      if (p.burst) {
        p.vy += 0.09
        p.alpha -= 0.025
        if (p.alpha <= 0) {
          particles.splice(i, 1)
          continue
        }
        ctx.fillStyle = `rgba(${p.rgb}, ${p.alpha})`
      } else {
        if (p.vy > 0 && p.y > canvas.height + 4) {
          p.y = -4
          p.x = Math.random() * canvas.width
        } else if (p.y < -4) {
          p.y = canvas.height + 4
          p.x = Math.random() * canvas.width
        } else if (p.y > canvas.height + 6) {
          p.y = -4
        }
        if (p.x < -6) p.x = canvas.width + 4
        if (p.x > canvas.width + 6) p.x = -4
        ctx.fillStyle = `rgba(${ambientColor}, ${p.alpha})`
      }
      ctx.fillRect(Math.round(p.x), Math.round(p.y), p.size, p.size)
    }
    rafId = requestAnimationFrame(tick)
  }
  stopEmbers()
  rafId = requestAnimationFrame(tick)
}

watch(
  () => props.biome,
  () => {
    for (let i = particles.length - 1; i >= 0; i -= 1) {
      if (!particles[i]?.burst) particles.splice(i, 1)
    }
    if (emberCanvas.value) {
      const w = emberCanvas.value.width || 640
      const h = emberCanvas.value.height || 340
      const isSnow = props.biome === 'snowy_field'
      const isDesert = props.biome === 'desert'
      const isTindirin = props.biome === 'tindirin'
      for (let i = 0; i < 28; i += 1) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          vy: isSnow
            ? 0.45 + Math.random() * 0.65
            : isTindirin
              ? -(0.55 + Math.random() * 0.75)
              : isDesert
                ? (Math.random() - 0.5) * 0.25
                : -(0.22 + Math.random() * 0.42),
          vx: isDesert
            ? -(0.85 + Math.random() * 0.95)
            : (Math.random() - 0.5) * 0.32,
          size: isSnow ? 2 + Math.floor(Math.random() * 3) : 2 + Math.floor(Math.random() * 2),
          alpha: 0.28 + Math.random() * 0.52,
          rgb: '251, 191, 36',
          burst: false,
        })
      }
    }
  },
)

onMounted(() => {
  startEmbers()
})

onBeforeUnmount(() => {
  stopEmbers()
  if (shakeRafId !== null) cancelAnimationFrame(shakeRafId)
  if (attackTimer) clearTimeout(attackTimer)
  if (shakeTimer) clearTimeout(shakeTimer)
  if (hitStopTimer) clearTimeout(hitStopTimer)
  if (crackTimer) clearTimeout(crackTimer)
  if (buffTimer) clearTimeout(buffTimer)
})
</script>

<template>
  <section
    class="stage-card"
    :class="{ 'stage-paused': scenePaused || hitStopActive }"
    aria-label="2D Medieval Arena"
  >
    <div class="stage-content stack" style="gap: 0.75rem">
      <!-- Top RPG HUD -->
      <div class="stage-hud">
        <div class="row">
          <span class="pill font-pixel" style="font-size: 0.6rem">
            {{ realm.name.toUpperCase() }}
          </span>
          <span class="pill pill-warn font-pixel" style="font-size: 0.6rem">
            CATEGORY: {{ displayedCategory }}
          </span>
          <span
            class="pill"
            :class="
              difficulty === 'hard'
                ? 'pill-danger'
                : difficulty === 'medium'
                  ? 'pill-warn'
                  : 'pill-arcane'
            "
          >
            {{ enemyName }} ({{ difficultyLabel }})
          </span>
          <span
            class="pill"
            :class="{
              'pill-accent': status === 'won',
              'pill-danger': status === 'lost',
            }"
          >
            {{ statusBadge }}
          </span>
        </div>

        <div class="row">
          <span class="pill">
            Turns Left: <strong>{{ max - used }}</strong> / {{ max }}
          </span>
          <button
            type="button"
            class="btn btn-ghost"
            style="padding: 0.35rem 0.7rem; font-size: 0.8rem"
            @click="togglePause"
          >
            {{ scenePaused ? 'Play Scene' : 'Pause Scene' }}
          </button>
          <button
            type="button"
            class="btn btn-primary"
            style="padding: 0.35rem 0.85rem; font-size: 0.82rem"
            :disabled="busy"
            @click="$emit('newGame')"
          >
            New Quest
          </button>
        </div>
      </div>

      <!-- High-Detail Biome-Themed 2D Pixel Arena -->
      <div class="stage-scene" :style="shakeStyle">
        <svg
          class="dungeon-bg"
          viewBox="0 0 320 180"
          preserveAspectRatio="xMidYMid slice"
          shape-rendering="crispEdges"
          aria-hidden="true"
        >
          <!-- 1. DUNGEON: Dark Stone Crypt, Iron Portcullis, Skull Alcoves & Wall Torches -->
          <template v-if="biome === 'dungeon'">
            <rect x="0" y="0" width="320" height="126" fill="#171117" />
            <rect x="0" y="0" width="320" height="14" fill="#100b10" />
            <!-- Ashlar stonework masonry -->
            <g fill="#221921">
              <rect x="0" y="18" width="44" height="14" />
              <rect x="48" y="18" width="52" height="14" />
              <rect x="220" y="18" width="52" height="14" />
              <rect x="276" y="18" width="44" height="14" />
              <rect x="12" y="36" width="50" height="14" />
              <rect x="256" y="36" width="50" height="14" />
              <rect x="0" y="54" width="40" height="16" />
              <rect x="276" y="54" width="44" height="16" />
              <rect x="8" y="74" width="48" height="16" />
              <rect x="264" y="74" width="48" height="16" />
              <rect x="0" y="94" width="42" height="16" />
              <rect x="272" y="94" width="48" height="16" />
            </g>
            <!-- Central Crypt Iron Portcullis Arch -->
            <rect x="98" y="18" width="124" height="108" fill="#2c222a" />
            <rect x="106" y="24" width="108" height="102" fill="#09070b" />
            <rect x="114" y="28" width="92" height="98" fill="#0d0a12" />
            <g fill="#3f3f46">
              <rect x="120" y="26" width="4" height="100" />
              <rect x="136" y="26" width="4" height="100" />
              <rect x="152" y="26" width="4" height="100" />
              <rect x="168" y="26" width="4" height="100" />
              <rect x="184" y="26" width="4" height="100" />
              <rect x="200" y="26" width="4" height="100" />
              <rect x="112" y="48" width="96" height="4" />
              <rect x="112" y="84" width="96" height="4" />
            </g>
            <!-- Hanging Chains & Pillars -->
            <rect x="34" y="0" width="2" height="42" fill="#52525b" />
            <rect x="284" y="0" width="2" height="38" fill="#52525b" />
            <rect x="86" y="18" width="12" height="108" fill="#322730" />
            <rect x="222" y="18" width="12" height="108" fill="#322730" />
            <!-- Skull Alcoves -->
            <rect x="18" y="54" width="18" height="22" fill="#090609" />
            <rect x="23" y="62" width="8" height="7" fill="#cbd5e1" />
            <rect x="24" y="65" width="2" height="2" fill="#090609" />
            <rect x="28" y="65" width="2" height="2" fill="#090609" />
            <rect x="284" y="54" width="18" height="22" fill="#090609" />
            <rect x="289" y="62" width="8" height="7" fill="#cbd5e1" />
            <rect x="290" y="65" width="2" height="2" fill="#090609" />
            <rect x="294" y="65" width="2" height="2" fill="#090609" />
            <!-- Wall Torches with Warm Amber Glow -->
            <rect x="52" y="34" width="28" height="28" fill="#f59e0b" fill-opacity="0.14" />
            <rect x="240" y="34" width="28" height="28" fill="#f59e0b" fill-opacity="0.14" />
            <rect x="64" y="54" width="4" height="16" fill="#78350f" />
            <rect x="252" y="54" width="4" height="16" fill="#78350f" />
            <g class="torch-flame">
              <rect x="62" y="42" width="8" height="12" fill="#ea580c" />
              <rect x="64" y="44" width="4" height="8" fill="#fbbf24" />
              <rect x="65" y="47" width="2" height="4" fill="#fef9c3" />
              <rect x="250" y="42" width="8" height="12" fill="#ea580c" />
              <rect x="252" y="44" width="4" height="8" fill="#fbbf24" />
              <rect x="253" y="47" width="2" height="4" fill="#fef9c3" />
            </g>
            <!-- Cracked Crypt Flagstones & Runic Pedestal -->
            <rect x="0" y="126" width="320" height="54" fill="#231915" />
            <rect x="0" y="126" width="320" height="3" fill="#7c5b28" />
            <g fill="#2e211b">
              <rect x="6" y="134" width="54" height="16" />
              <rect x="68" y="134" width="58" height="16" />
              <rect x="194" y="134" width="58" height="16" />
              <rect x="258" y="134" width="56" height="16" />
              <rect x="24" y="156" width="70" height="18" />
              <rect x="226" y="156" width="70" height="18" />
            </g>
            <rect x="132" y="142" width="56" height="18" fill="#140d0a" />
            <rect x="138" y="145" width="44" height="12" fill="#f59e0b" fill-opacity="0.32" />
          </template>

          <!-- 2. WHISPERING FOREST: Midnight Mist, Gnarled Pines, Moon & Bioluminescent Fungi -->
          <template v-else-if="biome === 'forest'">
            <rect x="0" y="0" width="320" height="126" fill="#081a14" />
            <rect x="0" y="0" width="320" height="46" fill="#061210" />
            <!-- Pale Crescent Moon & Stars -->
            <rect x="246" y="16" width="14" height="14" fill="#d1fae5" fill-opacity="0.85" />
            <rect x="250" y="18" width="10" height="10" fill="#061210" />
            <rect x="34" y="14" width="2" height="2" fill="#6ee7b7" fill-opacity="0.6" />
            <rect x="116" y="20" width="2" height="2" fill="#a7f3d0" fill-opacity="0.5" />
            <rect x="192" y="12" width="2" height="2" fill="#6ee7b7" fill-opacity="0.7" />
            <!-- Distant Dark Pine Ridge -->
            <g fill="#0c261d">
              <polygon points="0,126 24,44 48,126" />
              <polygon points="44,126 74,36 104,126" />
              <polygon points="108,126 138,48 168,126" />
              <polygon points="172,126 202,38 232,126" />
              <polygon points="236,126 266,46 296,126" />
              <polygon points="276,126 302,52 320,126" />
            </g>
            <!-- Foreground Gnarled Dead Trees & Hanging Vines -->
            <g fill="#121e17">
              <rect x="10" y="0" width="18" height="126" />
              <rect x="28" y="34" width="24" height="6" />
              <rect x="46" y="22" width="6" height="16" />
              <rect x="290" y="0" width="20" height="126" />
              <rect x="266" y="42" width="24" height="6" />
              <rect x="262" y="30" width="6" height="16" />
            </g>
            <g fill="#166534">
              <rect x="38" y="0" width="2" height="36" />
              <rect x="64" y="0" width="3" height="28" />
              <rect x="148" y="0" width="2" height="32" />
              <rect x="224" y="0" width="3" height="38" />
              <rect x="274" y="0" width="2" height="30" />
            </g>
            <!-- Eerie Forest Mist Band -->
            <rect x="0" y="102" width="320" height="24" fill="#10b981" fill-opacity="0.1" />
            <rect x="0" y="114" width="320" height="12" fill="#34d399" fill-opacity="0.12" />
            <!-- Mossy Floor, Twisted Roots & Glowing Mushrooms -->
            <rect x="0" y="126" width="320" height="54" fill="#13251a" />
            <rect x="0" y="126" width="320" height="4" fill="#10b981" fill-opacity="0.45" />
            <rect x="18" y="120" width="8" height="6" fill="#065f46" />
            <rect x="16" y="118" width="12" height="4" fill="#34d399" />
            <rect x="288" y="121" width="6" height="5" fill="#065f46" />
            <rect x="285" y="118" width="12" height="4" fill="#34d399" />
            <rect x="132" y="142" width="56" height="18" fill="#0b1610" />
            <rect x="140" y="146" width="40" height="10" fill="#10b981" fill-opacity="0.32" />
          </template>

          <!-- 3. MOONLIT LAKE: Giant Full Moon, Reflections, Jagged Cliffs & Pier Lanterns -->
          <template v-else-if="biome === 'lake'">
            <rect x="0" y="0" width="320" height="126" fill="#081626" />
            <rect x="0" y="0" width="320" height="68" fill="#06101c" />
            <!-- Giant Full Moon & Glow -->
            <rect x="132" y="12" width="56" height="56" fill="#38bdf8" fill-opacity="0.1" />
            <rect x="142" y="20" width="36" height="36" fill="#bae6fd" />
            <rect x="146" y="24" width="28" height="28" fill="#e0f2fe" />
            <rect x="150" y="30" width="8" height="6" fill="#7dd3fc" fill-opacity="0.4" />
            <!-- Starry Night & Jagged Cliffs -->
            <rect x="28" y="14" width="2" height="2" fill="#e0f2fe" />
            <rect x="86" y="24" width="2" height="2" fill="#7dd3fc" />
            <rect x="234" y="18" width="2" height="2" fill="#e0f2fe" />
            <rect x="288" y="28" width="2" height="2" fill="#7dd3fc" />
            <polygon points="0,94 0,44 38,56 76,94" fill="#0b2033" />
            <polygon points="244,94 282,52 320,40 320,94" fill="#0b2033" />
            <!-- Rippling Moonlit Water -->
            <rect x="0" y="92" width="320" height="34" fill="#0c2d48" />
            <rect x="0" y="92" width="320" height="2" fill="#38bdf8" fill-opacity="0.35" />
            <g fill="#7dd3fc" fill-opacity="0.45">
              <rect x="136" y="97" width="48" height="2" />
              <rect x="144" y="104" width="32" height="2" />
              <rect x="138" y="112" width="44" height="2" />
              <rect x="150" y="119" width="20" height="2" />
            </g>
            <!-- Weathered Pier Pilings & Cyan Lanterns -->
            <rect x="26" y="54" width="8" height="76" fill="#1e293b" />
            <rect x="286" y="54" width="8" height="76" fill="#1e293b" />
            <rect x="22" y="64" width="16" height="16" fill="#22d3ee" fill-opacity="0.2" />
            <rect x="282" y="64" width="16" height="16" fill="#22d3ee" fill-opacity="0.2" />
            <rect x="27" y="68" width="6" height="8" fill="#67e8f9" />
            <rect x="287" y="68" width="6" height="8" fill="#67e8f9" />
            <!-- Ancient Wet Stone Pier Deck -->
            <rect x="0" y="126" width="320" height="54" fill="#112233" />
            <rect x="0" y="126" width="320" height="3" fill="#38bdf8" fill-opacity="0.48" />
            <g fill="#193047">
              <rect x="10" y="132" width="48" height="44" />
              <rect x="66" y="132" width="48" height="44" />
              <rect x="206" y="132" width="48" height="44" />
              <rect x="262" y="132" width="48" height="44" />
            </g>
            <rect x="132" y="142" width="56" height="18" fill="#091522" />
            <rect x="140" y="146" width="40" height="10" fill="#22d3ee" fill-opacity="0.32" />
          </template>

          <!-- 4. OBSIDIAN CASTLE: Gothic Cathedral, Crimson Stained-Glass Windows & Banners -->
          <template v-else-if="biome === 'castle'">
            <rect x="0" y="0" width="320" height="126" fill="#120b1d" />
            <rect x="0" y="0" width="320" height="14" fill="#0b0612" />
            <!-- Pointed Stained-Glass Gothic Windows -->
            <g>
              <rect x="82" y="24" width="36" height="72" fill="#2e1065" />
              <rect x="86" y="28" width="28" height="64" fill="#4c1d95" />
              <rect x="96" y="34" width="8" height="52" fill="#f43f5e" fill-opacity="0.55" />
              <rect x="86" y="54" width="28" height="6" fill="#0b0612" />

              <rect x="142" y="18" width="36" height="78" fill="#2e1065" />
              <rect x="146" y="22" width="28" height="70" fill="#581c87" />
              <rect x="156" y="28" width="8" height="58" fill="#fb7185" fill-opacity="0.65" />
              <rect x="146" y="52" width="28" height="6" fill="#0b0612" />

              <rect x="202" y="24" width="36" height="72" fill="#2e1065" />
              <rect x="206" y="28" width="28" height="64" fill="#4c1d95" />
              <rect x="216" y="34" width="8" height="52" fill="#f43f5e" fill-opacity="0.55" />
              <rect x="206" y="54" width="28" height="6" fill="#0b0612" />
            </g>
            <!-- Obsidian Pillars & Crimson Royal Banners -->
            <g fill="#1c1528">
              <rect x="24" y="14" width="18" height="112" />
              <rect x="124" y="14" width="12" height="112" />
              <rect x="184" y="14" width="12" height="112" />
              <rect x="278" y="14" width="18" height="112" />
            </g>
            <rect x="54" y="22" width="16" height="44" fill="#881337" />
            <rect x="58" y="32" width="8" height="8" fill="#c084fc" />
            <rect x="250" y="22" width="16" height="44" fill="#881337" />
            <rect x="254" y="32" width="8" height="8" fill="#c084fc" />
            <!-- Arcane Purple Braziers -->
            <rect x="56" y="88" width="12" height="38" fill="#272038" />
            <rect x="252" y="88" width="12" height="38" fill="#272038" />
            <g class="torch-flame">
              <rect x="58" y="76" width="8" height="12" fill="#9333ea" />
              <rect x="60" y="78" width="4" height="8" fill="#e9d5ff" />
              <rect x="254" y="76" width="8" height="12" fill="#9333ea" />
              <rect x="256" y="78" width="4" height="8" fill="#e9d5ff" />
            </g>
            <!-- Checkered Obsidian Marble Floor -->
            <rect x="0" y="126" width="320" height="54" fill="#1b1326" />
            <rect x="0" y="126" width="320" height="3" fill="#c084fc" fill-opacity="0.5" />
            <g fill="#261c36">
              <rect x="0" y="130" width="40" height="22" />
              <rect x="80" y="130" width="40" height="22" />
              <rect x="200" y="130" width="40" height="22" />
              <rect x="280" y="130" width="40" height="22" />
              <rect x="40" y="152" width="40" height="28" />
              <rect x="240" y="152" width="40" height="28" />
            </g>
            <rect x="132" y="142" width="56" height="18" fill="#0e0916" />
            <rect x="140" y="146" width="40" height="10" fill="#a855f7" fill-opacity="0.35" />
          </template>

          <!-- 5. SNOWY FIELD: Polar Aurora Borealis, Frozen Peaks, Ice Spires & Snowdrifts -->
          <template v-else-if="biome === 'snowy_field'">
            <rect x="0" y="0" width="320" height="126" fill="#091b2e" />
            <!-- Aurora Borealis Ribbons -->
            <rect x="16" y="14" width="180" height="14" fill="#2dd4bf" fill-opacity="0.18" />
            <rect x="90" y="24" width="210" height="14" fill="#38bdf8" fill-opacity="0.18" />
            <rect x="40" y="34" width="190" height="10" fill="#a855f7" fill-opacity="0.14" />
            <!-- Stars -->
            <rect x="28" y="12" width="2" height="2" fill="#e0f2fe" />
            <rect x="152" y="10" width="2" height="2" fill="#bae6fd" />
            <rect x="268" y="16" width="2" height="2" fill="#e0f2fe" />
            <!-- Jagged Glacial Mountains -->
            <polygon points="0,126 52,42 108,126" fill="#13314d" />
            <polygon points="52,42 36,68 68,68" fill="#cbd5e1" />
            <polygon points="84,126 154,32 224,126" fill="#183d5e" />
            <polygon points="154,32 132,64 176,64" fill="#e2e8f0" />
            <polygon points="196,126 262,48 320,126" fill="#13314d" />
            <polygon points="262,48 244,74 280,74" fill="#cbd5e1" />
            <!-- Crystal Ice Spires -->
            <polygon points="20,126 32,74 44,126" fill="#38bdf8" fill-opacity="0.45" />
            <polygon points="274,126 288,72 302,126" fill="#67e8f9" fill-opacity="0.45" />
            <!-- Frozen Snowdrift Floor -->
            <rect x="0" y="126" width="320" height="54" fill="#16324a" />
            <rect x="0" y="126" width="320" height="5" fill="#bae6fd" fill-opacity="0.65" />
            <rect x="24" y="142" width="74" height="8" fill="#7dd3fc" fill-opacity="0.22" />
            <rect x="220" y="148" width="76" height="8" fill="#7dd3fc" fill-opacity="0.22" />
            <rect x="132" y="142" width="56" height="18" fill="#0d2033" />
            <rect x="140" y="146" width="40" height="10" fill="#38bdf8" fill-opacity="0.38" />
          </template>

          <!-- 6. SUNSCORCHED DESERT: Blood Eclipse Sun, Pyramids, Obelisks & Blazing Braziers -->
          <template v-else-if="biome === 'desert'">
            <rect x="0" y="0" width="320" height="126" fill="#2a1209" />
            <rect x="0" y="0" width="320" height="58" fill="#1d0b06" />
            <!-- Solar Eclipse Sun & Horizon Glow -->
            <rect x="128" y="20" width="64" height="64" fill="#f97316" fill-opacity="0.16" />
            <rect x="142" y="34" width="36" height="36" fill="#fbbf24" />
            <rect x="148" y="40" width="24" height="24" fill="#fef08a" />
            <!-- Distant Pyramids & Sandstone Obelisks -->
            <polygon points="24,126 84,54 144,126" fill="#5c2d14" />
            <polygon points="84,54 84,126 144,126" fill="#45200d" />
            <polygon points="186,126 246,48 306,126" fill="#6b3416" />
            <polygon points="246,48 246,126 306,126" fill="#4a220e" />
            <!-- Cracked Temple Sandstone Pillars -->
            <rect x="22" y="38" width="16" height="88" fill="#78350f" />
            <rect x="282" y="38" width="16" height="88" fill="#78350f" />
            <g class="torch-flame">
              <rect x="25" y="24" width="10" height="14" fill="#ea580c" />
              <rect x="27" y="26" width="6" height="10" fill="#fde047" />
              <rect x="285" y="24" width="10" height="14" fill="#ea580c" />
              <rect x="287" y="26" width="6" height="10" fill="#fde047" />
            </g>
            <!-- Golden Sand & Carved Sandstone Arena -->
            <rect x="0" y="126" width="320" height="54" fill="#3a210f" />
            <rect x="0" y="126" width="320" height="4" fill="#f59e0b" fill-opacity="0.6" />
            <rect x="0" y="130" width="320" height="10" fill="#5c3518" />
            <rect x="132" y="142" width="56" height="18" fill="#211208" />
            <rect x="140" y="146" width="40" height="10" fill="#fbbf24" fill-opacity="0.4" />
          </template>

          <!-- 7. TINDIRIN: Volcanic Caldera, Erupting Magma Falls & Molten Basalt Platform -->
          <template v-else>
            <rect x="0" y="0" width="320" height="126" fill="#1c080a" />
            <rect x="0" y="0" width="320" height="44" fill="#120406" />
            <!-- Ash Clouds & Blood Sky Glow -->
            <rect x="0" y="76" width="320" height="50" fill="#dc2626" fill-opacity="0.16" />
            <rect x="44" y="20" width="90" height="12" fill="#451a1d" fill-opacity="0.65" />
            <rect x="184" y="16" width="100" height="14" fill="#451a1d" fill-opacity="0.65" />
            <!-- Erupting Volcanic Peaks & Lava Cascades -->
            <polygon points="0,126 56,42 114,126" fill="#2b0d10" />
            <polygon points="102,126 160,26 218,126" fill="#3b1114" />
            <polygon points="206,126 264,44 320,126" fill="#2b0d10" />
            <!-- Flowing Magma Falls -->
            <rect x="155" y="34" width="10" height="92" fill="#ea580c" />
            <rect x="158" y="36" width="4" height="90" fill="#fbbf24" />
            <rect x="54" y="54" width="5" height="72" fill="#dc2626" />
            <rect x="262" y="56" width="5" height="70" fill="#dc2626" />
            <!-- Obsidian Fortress Spires -->
            <rect x="16" y="36" width="14" height="90" fill="#1a090c" />
            <rect x="290" y="36" width="14" height="90" fill="#1a090c" />
            <g class="torch-flame">
              <rect x="19" y="22" width="8" height="14" fill="#f97316" />
              <rect x="21" y="24" width="4" height="9" fill="#fef08a" />
              <rect x="293" y="22" width="8" height="14" fill="#f97316" />
              <rect x="295" y="24" width="4" height="9" fill="#fef08a" />
            </g>
            <!-- Cracked Basalt Floor over Molten Lava -->
            <rect x="0" y="126" width="320" height="54" fill="#1e0b0c" />
            <rect x="0" y="126" width="320" height="4" fill="#f97316" fill-opacity="0.72" />
            <rect x="18" y="144" width="66" height="3" fill="#ea580c" fill-opacity="0.6" />
            <rect x="234" y="152" width="68" height="3" fill="#ea580c" fill-opacity="0.6" />
            <rect x="132" y="142" width="56" height="18" fill="#120607" />
            <rect x="140" y="146" width="40" height="10" fill="#fb923c" fill-opacity="0.45" />
          </template>
        </svg>

        <canvas ref="emberCanvas" class="stage-canvas" aria-hidden="true" />

        <!-- Pixel-Art VFX Projectile Layer -->
        <div
          v-if="playingAttack && attack"
          :key="attackSeq"
          class="attack-layer"
          :style="{ '--atk-dur': `${attackDurationMs}ms` }"
          aria-hidden="true"
        >
          <div class="attack-banner" :style="{ borderColor: attack.color }">
            <div class="font-pixel" :style="{ fontSize: '0.72rem', color: attack.color }">
              {{ attack.banner }}
            </div>
            <div class="muted" style="font-size: 0.75rem; margin-top: 0.2rem">
              {{ attack.reason }}
            </div>
          </div>

          <div
            v-if="attack.direction === 'hero-to-mage' && attack.kind === 'lightning'"
            class="attack-lightning-wrap attack-lightning"
          >
            <div
              class="px-sprite px-pet-idle"
              :style="{
                width: '128px',
                height: '128px',
                backgroundImage: `url(/sprites/vfx/${attack.vfx}.png)`,
                filter: `drop-shadow(0 0 12px ${attack.color})`,
              }"
            />
          </div>

          <div
            v-else
            class="attack-projectile"
            :class="projectileClass"
          >
            <div
              class="px-sprite px-pet-idle"
              :style="{
                width: '96px',
                height: '96px',
                backgroundImage: `url(/sprites/vfx/${attack.vfx}.png)`,
                filter: `drop-shadow(0 0 10px ${attack.color})`,
              }"
            />
          </div>
        </div>

        <!-- Left: Equipped Hero + Pet -->
        <div
          class="actor-col"
          style="z-index: 2"
          :class="{
            'actor-hit actor-flash': heroHit,
            'actor-lunge-right': heroAttacking && !heroHit,
          }"
        >
          <HeroSprite
            :armor-id="armorId"
            :sword-id="swordId"
            :pet-id="petId"
            size="md"
            :active="busy"
            :attacking="heroAttacking"
            :buff-active="hasActiveBuff"
          />
          <span class="nameplate">@{{ playerTag }}</span>
        </div>

        <!-- Center: Mystery Chest -->
        <div class="actor-col stage-center" style="padding-bottom: 0.25rem; z-index: 2">
          <svg
            width="86"
            height="76"
            viewBox="0 0 24 20"
            shape-rendering="crispEdges"
            aria-hidden="true"
          >
            <rect x="3" y="17" width="18" height="2" fill="rgba(0,0,0,0.45)" />
            <template v-if="status === 'won'">
              <rect x="4" y="2" width="16" height="4" fill="#78350f" />
              <rect x="6" y="6" width="12" height="3" fill="#fef08a" />
              <rect x="3" y="9" width="18" height="9" fill="#92400e" />
              <rect x="3" y="9" width="18" height="2" fill="#fbbf24" />
              <rect x="10" y="10" width="4" height="4" fill="#fef08a" />
            </template>
            <template v-else>
              <rect x="3" y="6" width="18" height="12" fill="#78350f" />
              <rect x="4" y="5" width="16" height="3" fill="#92400e" />
              <rect x="3" y="9" width="18" height="2" fill="#d97706" />
              <rect x="10" y="8" width="4" height="5" fill="#fbbf24" />
              <rect x="11" y="9" width="2" height="3" :fill="realm.accent" />
            </template>
          </svg>
          <span class="nameplate font-medieval" style="color: #fbbf24">
            {{ status === 'playing' ? 'Sealed Secret' : answer || 'Revealed' }}
          </span>
        </div>

        <!-- Right: Pixel Boss Sprite + Speech Bubble -->
        <div
          class="actor-col"
          style="z-index: 2"
          :class="{
            'actor-hit actor-flash': mageHit,
            'actor-lunge-left': bossAttacking && !mageHit,
          }"
        >
          <div
            :key="speechKey"
            class="speech-bubble bubble-animate"
            :class="bubbleClass"
          >
            {{ speech }}
          </div>

          <div :class="oracleClass">
            <div
              class="px-sprite"
              :class="bossAttacking ? 'px-strip-atk' : 'px-strip-idle'"
              :style="{
                width: `${bossPxSize}px`,
                height: `${bossPxSize}px`,
                backgroundImage: `url(${bossSheetUrl})`,
                filter: bossAuraFilter,
              }"
              aria-hidden="true"
            />
          </div>
          <span class="nameplate">{{ enemyName }}</span>
        </div>
      </div>

      <!-- Dynamic Pixel Turn Gems with Crack Animation -->
      <div
        class="gem-bar"
        :style="{ '--gem-count': max }"
        role="img"
        :aria-label="`${max - used} of ${max} turn crystals remaining`"
      >
        <div
          v-for="n in max"
          :key="n"
          class="gem"
          :class="{
            'gem-spent': n <= used,
            'gem-cracking': crackingGem === n,
          }"
        />
      </div>
    </div>
  </section>
</template>
