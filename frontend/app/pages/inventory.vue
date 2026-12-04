<script setup lang="ts">
import { storeToRefs } from 'pinia'

useHead({ title: 'Hero Armory' })

const shopStore = useShopStore()
const authStore = useAuthStore()
const audio = useAudio()
const { ownedGear, consumables, equipped, bonuses, loading } = storeToRefs(shopStore)
const { user } = storeToRefs(authStore)

const busyId = ref<string | null>(null)
const statusMsg = ref('')
const errorMsg = ref('')

const goldBonusPct = computed(() => Math.round((bonuses.value.gold_bonus_pct || 0) * 100))

onMounted(async () => {
  try {
    await shopStore.fetchInventory()
  } catch (err) {
    errorMsg.value = extractApiError(err, 'Unable to load Hero Armory.')
  }
})

async function handleEquip(itemId: string, name: string) {
  errorMsg.value = ''
  statusMsg.value = ''
  busyId.value = itemId
  try {
    await shopStore.equipItem(itemId)
    audio.playEquip()
    statusMsg.value = `${name} is now equipped.`
  } catch (err) {
    errorMsg.value = extractApiError(err, `Unable to equip ${name}.`)
  } finally {
    busyId.value = null
  }
}
</script>

<template>
  <main class="page-shell stack" style="gap: 1.25rem">
    <section class="rpg-grid-2">
      <!-- Left: Live Mannequin & Passive Totals -->
      <article class="card stack" style="gap: 0.9rem">
        <div class="between">
          <h1 class="card-title font-medieval" style="margin: 0; font-size: 1.35rem">
            Hero Armory
          </h1>
          <span class="pill pill-gold">
            <strong>{{ user?.gold ?? 0 }}</strong> Gold
          </span>
        </div>

        <div class="hero-pedestal">
          <HeroSprite
            :armor-id="equipped.armor"
            :sword-id="equipped.sword"
            :pet-id="equipped.pet"
            size="lg"
          />
        </div>

        <div class="stack" style="gap: 0.45rem">
          <strong style="font-size: 0.88rem; color: #fde68a">Active Loadout Passives</strong>
          <div class="stats-grid" style="grid-template-columns: repeat(3, 1fr)">
            <div class="stat-box">
              <div class="muted" style="font-size: 0.72rem">Extra Turns</div>
              <div class="stat-value" style="color: #6ee7b7">+{{ bonuses.extra_turns }}</div>
            </div>
            <div class="stat-box">
              <div class="muted" style="font-size: 0.72rem">Earlier Hint</div>
              <div class="stat-value" style="color: #d8b4fe">-{{ bonuses.hint_reduction }}t</div>
            </div>
            <div class="stat-box">
              <div class="muted" style="font-size: 0.72rem">Gold Bonus</div>
              <div class="stat-value" style="color: #fde047">+{{ goldBonusPct }}%</div>
            </div>
          </div>
        </div>

        <NuxtLink to="/shop" class="btn btn-primary">Visit Merchant's Shop</NuxtLink>
      </article>

      <!-- Right: Equipment Slots & Consumables Pouch -->
      <div class="stack" style="gap: 1rem">
        <div v-if="statusMsg" class="alert alert-success" role="status">{{ statusMsg }}</div>
        <div v-if="errorMsg" class="alert alert-error" role="alert">{{ errorMsg }}</div>
        <p v-if="loading && consumables.length === 0" class="muted">Inspecting gear chest...</p>

        <article
          v-for="slot in (['armor', 'sword', 'pet'] as const)"
          :key="slot"
          class="card stack"
          style="gap: 0.65rem"
        >
          <h2 class="font-medieval" style="margin: 0; font-size: 1.1rem; text-transform: capitalize">
            {{ slot }} Loadout
          </h2>

          <div class="rpg-card-grid">
            <div
              v-for="item in ownedGear[slot]"
              :key="item.id"
              class="stat-box between"
              style="gap: 0.6rem"
              :style="item.equipped ? 'border-color: #10b981; background: rgba(16, 185, 129, 0.12)' : ''"
            >
              <div>
                <div style="font-weight: 700">{{ item.name }}</div>
                <div class="muted" style="font-size: 0.78rem">{{ item.effect }}</div>
              </div>
              <button
                type="button"
                class="btn"
                :class="item.equipped ? 'btn-accent' : 'btn-primary'"
                style="padding: 0.38rem 0.75rem; font-size: 0.8rem"
                :disabled="item.equipped || busyId === item.id"
                @click="handleEquip(item.id, item.name)"
              >
                {{ item.equipped ? 'Equipped' : busyId === item.id ? 'Equipping...' : 'Equip' }}
              </button>
            </div>
          </div>
        </article>

        <article class="card stack" style="gap: 0.65rem">
          <div class="between">
            <h2 class="font-medieval" style="margin: 0; font-size: 1.1rem">
              Consumables Pouch
            </h2>
            <NuxtLink to="/play" class="btn btn-arcane" style="padding: 0.35rem 0.75rem; font-size: 0.82rem">
              Use in Quest
            </NuxtLink>
          </div>
          <div class="rpg-card-grid">
            <div v-for="c in consumables" :key="c.id" class="stat-box between">
              <div>
                <div style="font-weight: 700">{{ c.name }}</div>
                <div class="muted" style="font-size: 0.76rem">{{ c.effect }}</div>
              </div>
              <span class="pill pill-gold">x{{ c.quantity }}</span>
            </div>
          </div>
        </article>
      </div>
    </section>
  </main>
</template>
