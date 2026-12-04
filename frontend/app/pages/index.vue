<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { getRankTitle } from '~/utils/ranks'

useHead({ title: 'Home Hub' })

const authStore = useAuthStore()
const setupStore = useSetupStore()
const shopStore = useShopStore()
const { user, stats } = storeToRefs(authStore)

const tutorialDialogRef = ref<HTMLDialogElement | null>(null)
const tutorialOpen = ref(false)
const emberCanvas = ref<HTMLCanvasElement | null>(null)
let emberRaf: number | null = null

const rankMeta = computed(() =>
  getRankTitle(stats.value?.rank, stats.value?.total_score),
)

function openTutorial() {
  tutorialOpen.value = true
  const dlg = tutorialDialogRef.value
  if (dlg && !dlg.open) {
    dlg.showModal()
  }
}

function closeTutorial() {
  const dlg = tutorialDialogRef.value
  if (dlg?.open) {
    dlg.close()
  }
  tutorialOpen.value = false
}

function startEmbers() {
  if (!import.meta.client) return
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const canvas = emberCanvas.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const resize = () => {
    canvas.width = canvas.offsetWidth || window.innerWidth
    canvas.height = canvas.offsetHeight || window.innerHeight
  }
  resize()

  const sparks = Array.from({ length: 34 }, () => ({
    x: Math.random() * canvas.width,
    y: Math.random() * canvas.height,
    vy: -(0.28 + Math.random() * 0.55),
    vx: (Math.random() - 0.5) * 0.28,
    phase: Math.random() * Math.PI * 2,
    size: 2 + Math.floor(Math.random() * 3),
    alpha: 0.35 + Math.random() * 0.5,
    hot: Math.random() > 0.45,
  }))

  let t = 0
  const tick = () => {
    t += 0.025
    if (
      canvas.offsetWidth > 0 &&
      canvas.offsetHeight > 0 &&
      (canvas.width !== canvas.offsetWidth || canvas.height !== canvas.offsetHeight)
    ) {
      resize()
    }
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    for (const s of sparks) {
      s.y += s.vy
      s.x += s.vx + Math.sin(t + s.phase) * 0.22
      if (s.y < -6) {
        s.y = canvas.height + 6
        s.x = Math.random() * canvas.width
      }
      if (s.x < -6) s.x = canvas.width + 6
      if (s.x > canvas.width + 6) s.x = -6
      const flicker = 0.72 + Math.sin(t * 2.5 + s.phase) * 0.28
      ctx.fillStyle = s.hot
        ? `rgba(251, 191, 36, ${(s.alpha * flicker).toFixed(2)})`
        : `rgba(249, 115, 22, ${(s.alpha * flicker).toFixed(2)})`
      ctx.fillRect(Math.round(s.x), Math.round(s.y), s.size, s.size)
    }
    emberRaf = requestAnimationFrame(tick)
  }

  emberRaf = requestAnimationFrame(tick)
}

onMounted(async () => {
  startEmbers()
  await Promise.all([authStore.fetchMe(), shopStore.fetchInventory()])
})

onBeforeUnmount(() => {
  if (emberRaf !== null) {
    cancelAnimationFrame(emberRaf)
    emberRaf = null
  }
})
</script>

<template>
  <main class="home-title-screen">
    <div class="home-title-bg" aria-hidden="true" />
    <div class="home-torch-glow torch-l1" aria-hidden="true" />
    <div class="home-torch-glow torch-l2" aria-hidden="true" />
    <div class="home-torch-glow torch-r1" aria-hidden="true" />
    <div class="home-torch-glow torch-r2" aria-hidden="true" />
    <div class="home-mist-layer" aria-hidden="true" />
    <canvas ref="emberCanvas" class="home-ember-canvas" aria-hidden="true" />
    <div class="home-title-vignette" aria-hidden="true" />

    <section class="home-title-content">
      <div class="stack" style="align-items: center; gap: 0.55rem">
        <span class="pill pill-warn font-pixel" style="font-size: 0.62rem; letter-spacing: 0.08em">
          THE TRIAL OF TWENTY
        </span>
        <h1 class="home-title-heading font-medieval">
          Chronicles of Tindirin
        </h1>
      </div>

      <div v-if="user" class="home-hero-crest">
        <HeroSprite
          :armor-id="user.equipped_armor"
          :sword-id="user.equipped_sword"
          :pet-id="user.equipped_pet"
          size="sm"
        />
        <div class="stack" style="gap: 0.3rem; text-align: left">
          <div class="row" style="gap: 0.45rem">
            <strong style="color: #fef3c7; font-size: 0.95rem">@{{ user.in_game_id }}</strong>
            <span :class="rankMeta.badgeClass" style="font-size: 0.72rem; padding: 0.14rem 0.48rem">
              {{ rankMeta.title }}
            </span>
          </div>
          <div class="row" style="gap: 0.45rem; font-size: 0.78rem">
            <span class="pill pill-gold" style="padding: 0.14rem 0.55rem">
              <strong>{{ user.gold }}</strong> Gold
            </span>
            <span class="pill pill-accent" style="padding: 0.14rem 0.55rem">
              <strong>{{ stats?.total_score ?? 0 }}</strong> Glory
            </span>
          </div>
        </div>
      </div>

      <nav class="title-menu" aria-label="Title screen menu">
        <NuxtLink to="/play" class="btn btn-primary title-menu-btn title-menu-start">
          Start Quest
        </NuxtLink>
        <button type="button" class="btn btn-ghost title-menu-btn" @click="openTutorial">
          Tutorial
        </button>
        <button type="button" class="btn btn-ghost title-menu-btn" @click="setupStore.openModal()">
          Settings
        </button>
      </nav>
    </section>

    <!-- Native How-To-Play Tutorial Dialog -->
    <dialog
      ref="tutorialDialogRef"
      class="win-dialog"
      aria-labelledby="tutorial-title"
      closedby="any"
      @close="tutorialOpen = false"
    >
      <div class="win-inner stack" style="text-align: left; gap: 1rem">
        <div class="between">
          <div>
            <span class="pill pill-warn font-pixel" style="font-size: 0.58rem">ADVENTURER'S GUIDE</span>
            <h2 id="tutorial-title" class="font-medieval" style="margin: 0.4rem 0 0; font-size: 1.45rem; color: #fef3c7">
              How to Play
            </h2>
          </div>
          <button type="button" class="btn btn-ghost" style="padding: 0.35rem 0.7rem" @click="closeTutorial">
            Close
          </button>
        </div>

        <p class="muted" style="margin: 0">
          Outwit the realm boss before your turn crystals shatter. Every secret begins sealed as
          <strong>Unknown</strong> until clues reveal it.
        </p>

        <div class="stack" style="gap: 0.65rem">
          <div class="stat-box">
            <div class="pill pill-arcane" style="margin-bottom: 0.35rem">1. Probe the Oracle</div>
            <div class="muted" style="font-size: 0.85rem">
              Ask Yes/No questions in the Oracle Chronicle. Sharp questions strike the boss directly;
              wrong paths trigger realm boss counter-attacks.
            </div>
          </div>
          <div class="stat-box">
            <div class="pill pill-accent" style="margin-bottom: 0.35rem">2. Strike or Consume</div>
            <div class="muted" style="font-size: 0.85rem">
              Name the secret word directly anytime (e.g. <em>"elephant"</em> or <em>"is it a bike?"</em>)
              to unleash your victory finisher, or trigger your <strong>Consumable Belt</strong> mid-battle
              to reveal categories, add turns, summon an Oracle Scroll, or boost Gold.
            </div>
          </div>
          <div class="stat-box">
            <div class="pill pill-gold" style="margin-bottom: 0.35rem">3. Gear Up Across 7 Realms</div>
            <div class="muted" style="font-size: 0.85rem">
              Earn <strong>Glory</strong> to ascend from Knight to King, spend <strong>Gold</strong> on
              Armor, Swords, Pets &amp; Elixirs, and conquer 21 bosses on the <strong>World Map</strong>.
            </div>
          </div>
        </div>

        <div class="row" style="justify-content: flex-end">
          <NuxtLink to="/play" class="btn btn-primary" @click="closeTutorial">
            Embark Now
          </NuxtLink>
        </div>
      </div>
    </dialog>
  </main>
</template>
