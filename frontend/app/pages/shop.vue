<script setup lang="ts">
import { storeToRefs } from 'pinia'
import type { CatalogCategory, CatalogItem } from '~/stores/shop'

useHead({ title: "Merchant's Shop" })

const shopStore = useShopStore()
const authStore = useAuthStore()
const audio = useAudio()
const { items, loading } = storeToRefs(shopStore)
const { user } = storeToRefs(authStore)

const activeFilter = ref<'all' | CatalogCategory>('all')
const busyItemId = ref<string | null>(null)
const feedbackMsg = ref('')
const errorMsg = ref('')

const tabs: Array<{ id: 'all' | CatalogCategory; label: string }> = [
  { id: 'all', label: 'All Wares' },
  { id: 'armor', label: 'Armor' },
  { id: 'sword', label: 'Swords' },
  { id: 'pet', label: 'Pets' },
  { id: 'consumable', label: 'Battle Items' },
]

function swordPalette(id: string) {
  switch (id) {
    case 'elven_blade':
      return {
        blade: '#6ee7b7',
        edge: '#d1fae5',
        guard: '#fbbf24',
        gem: '#10b981',
        glow: 'rgba(52, 211, 153, 0.55)',
      }
    case 'sunfire_greatsword':
      return {
        blade: '#fb923c',
        edge: '#fef08a',
        guard: '#f59e0b',
        gem: '#ef4444',
        glow: 'rgba(249, 115, 22, 0.65)',
      }
    case 'frostbite_claymore':
      return {
        blade: '#38bdf8',
        edge: '#e0f2fe',
        guard: '#94a3b8',
        gem: '#0ea5e9',
        glow: 'rgba(56, 189, 248, 0.65)',
      }
    case 'voidbreaker_blade':
      return {
        blade: '#a855f7',
        edge: '#f3e8ff',
        guard: '#f59e0b',
        gem: '#ec4899',
        glow: 'rgba(168, 85, 247, 0.7)',
      }
    default:
      return {
        blade: '#94a3b8',
        edge: '#f1f5f9',
        guard: '#d97706',
        gem: '#dc2626',
        glow: 'rgba(226, 232, 240, 0.25)',
      }
  }
}

const filteredItems = computed(() => {
  if (activeFilter.value === 'all') return items.value
  return items.value.filter((item) => item.category === activeFilter.value)
})

onMounted(async () => {
  try {
    await shopStore.fetchShop()
  } catch (err) {
    errorMsg.value = extractApiError(err, 'Unable to load shop wares.')
  }
})

async function handleBuy(item: CatalogItem) {
  errorMsg.value = ''
  feedbackMsg.value = ''
  busyItemId.value = item.id
  try {
    const res = await shopStore.buyItem(item.id, 1)
    audio.playCoin()
    feedbackMsg.value = `Purchased ${item.name}! Remaining Gold: ${res.gold}.`
  } catch (err) {
    errorMsg.value = extractApiError(err, `Unable to buy ${item.name}.`)
  } finally {
    busyItemId.value = null
  }
}

async function handleEquip(item: CatalogItem) {
  errorMsg.value = ''
  feedbackMsg.value = ''
  busyItemId.value = item.id
  try {
    await shopStore.equipItem(item.id)
    audio.playEquip()
    feedbackMsg.value = `Equipped ${item.name}!`
  } catch (err) {
    errorMsg.value = extractApiError(err, `Unable to equip ${item.name}.`)
  } finally {
    busyItemId.value = null
  }
}
</script>

<template>
  <main class="page-shell stack" style="gap: 1.25rem">
    <section class="card between" style="flex-wrap: wrap; gap: 0.75rem">
      <div>
        <h1 class="card-title font-medieval" style="margin: 0; font-size: 1.5rem">
          Merchant's Shop
        </h1>
        <p class="muted" style="margin: 0.25rem 0 0">
          Forge Armor, temper Swords, adopt Companions, and stock Battle Elixirs.
        </p>
      </div>
      <div class="row">
        <span class="pill pill-gold" style="font-size: 0.95rem">
          <strong>{{ user?.gold ?? 0 }}</strong> Gold
        </span>
        <NuxtLink to="/inventory" class="btn btn-primary">Hero Armory</NuxtLink>
      </div>
    </section>

    <div class="tab-row" role="tablist" aria-label="Shop categories">
      <button
        v-for="tab in tabs"
        :key="tab.id"
        type="button"
        role="tab"
        :aria-selected="activeFilter === tab.id"
        class="btn"
        :class="activeFilter === tab.id ? 'btn-primary' : 'btn-ghost'"
        @click="activeFilter = tab.id"
      >
        {{ tab.label }}
      </button>
    </div>

    <div v-if="feedbackMsg" class="alert alert-success" role="status">
      {{ feedbackMsg }}
    </div>
    <div v-if="errorMsg" class="alert alert-error" role="alert">
      {{ errorMsg }}
    </div>

    <p v-if="loading && items.length === 0" class="muted">Opening merchant ledger...</p>

    <section class="rpg-card-grid">
      <article v-for="item in filteredItems" :key="item.id" class="card stack" style="gap: 0.65rem">
        <div class="between">
          <span class="pill" style="text-transform: uppercase; font-size: 0.72rem">
            {{ item.category }}
          </span>
          <span v-if="item.equipped" class="pill pill-accent">Equipped</span>
          <span v-else-if="item.category !== 'consumable' && item.owned" class="pill pill-arcane">
            Owned
          </span>
          <span v-else-if="item.category === 'consumable'" class="pill">
            In Bag: {{ item.quantity ?? 0 }}
          </span>
        </div>

        <!-- Visual Showcase Preview -->
        <div class="shop-item-preview" aria-hidden="true">
          <!-- Armor Sprite -->
          <div
            v-if="item.category === 'armor'"
            class="px-sprite px-strip-idle"
            style="width: 96px; height: 96px"
            :style="{ backgroundImage: `url(/sprites/hero/${item.id}.png)` }"
          />

          <!-- Pet Sprite -->
          <div
            v-else-if="item.category === 'pet' && item.id !== 'none'"
            class="px-sprite px-pet-idle"
            style="width: 76px; height: 76px"
            :style="{ backgroundImage: `url(/sprites/pets/${item.id}.png)` }"
          />

          <!-- Pixel Sword Icon -->
          <svg
            v-else-if="item.category === 'sword'"
            width="64"
            height="64"
            viewBox="0 0 16 16"
            shape-rendering="crispEdges"
            :style="{ filter: `drop-shadow(0 0 8px ${swordPalette(item.id).glow})` }"
          >
            <!-- Blade -->
            <rect x="12" y="1" width="3" height="2" :fill="swordPalette(item.id).edge" />
            <rect x="11" y="2" width="3" height="2" :fill="swordPalette(item.id).blade" />
            <rect x="9" y="4" width="3" height="2" :fill="swordPalette(item.id).edge" />
            <rect x="10" y="3" width="2" height="2" :fill="swordPalette(item.id).blade" />
            <rect x="7" y="6" width="3" height="2" :fill="swordPalette(item.id).blade" />
            <rect x="8" y="5" width="2" height="2" :fill="swordPalette(item.id).edge" />
            <rect x="5" y="8" width="3" height="2" :fill="swordPalette(item.id).blade" />
            <!-- Crossguard -->
            <rect x="3" y="8" width="2" height="2" :fill="swordPalette(item.id).guard" />
            <rect x="6" y="11" width="2" height="2" :fill="swordPalette(item.id).guard" />
            <rect x="4" y="9" width="3" height="3" :fill="swordPalette(item.id).guard" />
            <!-- Hilt & Pommel -->
            <rect x="2" y="11" width="3" height="2" fill="#78350f" />
            <rect x="1" y="13" width="2" height="2" :fill="swordPalette(item.id).gem" />
          </svg>

          <!-- Consumable Pixel Icons -->
          <svg
            v-else-if="item.id === 'elixir_reveal'"
            width="64"
            height="64"
            viewBox="0 0 16 16"
            shape-rendering="crispEdges"
            style="filter: drop-shadow(0 0 8px rgba(16, 185, 129, 0.55))"
          >
            <rect x="6" y="1" width="4" height="2" fill="#92400e" />
            <rect x="6" y="3" width="4" height="2" fill="#cbd5e1" />
            <rect x="4" y="5" width="8" height="8" fill="#065f46" />
            <rect x="3" y="7" width="10" height="5" fill="#10b981" />
            <rect x="5" y="8" width="6" height="4" fill="#6ee7b7" />
            <rect x="5" y="7" width="2" height="2" fill="#ecfdf5" />
            <rect x="4" y="13" width="8" height="2" fill="#047857" />
          </svg>

          <svg
            v-else-if="item.id === 'hourglass_time'"
            width="64"
            height="64"
            viewBox="0 0 16 16"
            shape-rendering="crispEdges"
            style="filter: drop-shadow(0 0 8px rgba(56, 189, 248, 0.5))"
          >
            <rect x="3" y="1" width="10" height="2" fill="#d97706" />
            <rect x="3" y="13" width="10" height="2" fill="#d97706" />
            <rect x="4" y="3" width="8" height="3" fill="#bae6fd" />
            <rect x="5" y="4" width="6" height="2" fill="#fde047" />
            <rect x="6" y="6" width="4" height="4" fill="#7dd3fc" />
            <rect x="7" y="7" width="2" height="2" fill="#fbbf24" />
            <rect x="4" y="10" width="8" height="3" fill="#bae6fd" />
            <rect x="5" y="11" width="6" height="2" fill="#f59e0b" />
          </svg>

          <svg
            v-else-if="item.id === 'oracle_scroll'"
            width="64"
            height="64"
            viewBox="0 0 16 16"
            shape-rendering="crispEdges"
            style="filter: drop-shadow(0 0 8px rgba(168, 85, 247, 0.55))"
          >
            <rect x="3" y="2" width="10" height="3" fill="#fde68a" />
            <rect x="4" y="5" width="8" height="6" fill="#f3e3c3" />
            <rect x="6" y="6" width="4" height="1" fill="#9333ea" />
            <rect x="5" y="8" width="6" height="1" fill="#7e22ce" />
            <rect x="3" y="11" width="10" height="3" fill="#fbbf24" />
            <rect x="7" y="9" width="2" height="3" fill="#e11d48" />
          </svg>

          <svg
            v-else
            width="64"
            height="64"
            viewBox="0 0 16 16"
            shape-rendering="crispEdges"
            style="filter: drop-shadow(0 0 8px rgba(251, 191, 36, 0.6))"
          >
            <rect x="5" y="2" width="6" height="2" fill="#fbbf24" />
            <rect x="3" y="4" width="10" height="8" fill="#f59e0b" />
            <rect x="4" y="5" width="8" height="6" fill="#fde047" />
            <rect x="6" y="6" width="4" height="4" fill="#dc2626" />
            <rect x="7" y="7" width="2" height="2" fill="#fef08a" />
            <rect x="5" y="12" width="6" height="2" fill="#d97706" />
          </svg>
        </div>

        <div>
          <h2 class="font-medieval" style="margin: 0; font-size: 1.15rem; color: #fef3c7">
            {{ item.name }}
          </h2>
          <p class="muted" style="margin: 0.25rem 0 0; font-size: 0.84rem">
            {{ item.visual }}
          </p>
        </div>

        <div class="pill pill-warn" style="width: fit-content">
          {{ item.effect }}
        </div>

        <div class="between" style="margin-top: auto; padding-top: 0.4rem">
          <strong style="color: #fde047">
            {{ item.cost === 0 ? 'Free Starter' : `${item.cost} Gold` }}
          </strong>

          <div class="row" style="gap: 0.4rem">
            <button
              v-if="item.category !== 'consumable' && item.owned && !item.equipped"
              type="button"
              class="btn btn-accent"
              style="padding: 0.42rem 0.8rem; font-size: 0.84rem"
              :disabled="busyItemId === item.id"
              @click="handleEquip(item)"
            >
              Equip
            </button>

            <button
              v-else-if="item.category === 'consumable' || !item.owned"
              type="button"
              class="btn btn-primary"
              style="padding: 0.42rem 0.85rem; font-size: 0.84rem"
              :disabled="busyItemId === item.id || !item.can_afford"
              @click="handleBuy(item)"
            >
              {{ busyItemId === item.id ? 'Buying...' : item.can_afford ? 'Buy' : 'Need Gold' }}
            </button>
          </div>
        </div>
      </article>
    </section>
  </main>
</template>
