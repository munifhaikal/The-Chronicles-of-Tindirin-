<script setup lang="ts">
import { storeToRefs } from 'pinia'
import type { OracleMood } from '~/components/MedievalStage.vue'
import type { Difficulty } from '~/stores/game'
import {
  resolveAttackForSecret,
  resolveBossCounterattack,
  resolveTurnAttack,
  type AttackMeta,
} from '~/utils/attacks'
import { getRealm, type BiomeId } from '~/utils/realms'

useHead({ title: 'Quest Arena' })

const route = useRoute()
const gameStore = useGameStore()
const authStore = useAuthStore()
const shopStore = useShopStore()
const audio = useAudio()

const { currentGame, gameList } = storeToRefs(gameStore)
const { user } = storeToRefs(authStore)
const { consumables } = storeToRefs(shopStore)

const selectedBiome = ref<BiomeId>('dungeon')
const selectedDifficulty = ref<Difficulty>('easy')
const moveText = ref('')
const busy = ref(false)
const lastAction = ref<'ask' | 'hint' | null>(null)
const hitCount = ref(0)
const moveError = ref('')
const pageError = ref('')
const showWinModal = ref(false)
const feedRef = ref<HTMLElement | null>(null)
const activeAttack = ref<AttackMeta | null>(null)
const attackSeq = ref(0)
let modalDelayTimer: ReturnType<typeof setTimeout> | null = null

const activeRealm = computed(() =>
  getRealm(currentGame.value?.biome || selectedBiome.value),
)

const canChangeDifficulty = computed(
  () => !currentGame.value || (currentGame.value.status === 'playing' && currentGame.value.used === 0),
)

const lastHostLine = computed(() => {
  const hist = currentGame.value?.history ?? []
  for (let i = hist.length - 1; i >= 0; i -= 1) {
    if (hist[i]?.who === 'host') {
      return hist[i]!.text
    }
  }
  return ''
})

const oracleMood = computed<OracleMood>(() => {
  if (busy.value) {
    return lastAction.value === 'hint' ? 'hint' : 'thinking'
  }
  const g = currentGame.value
  if (!g) return 'idle'
  if (g.status === 'won') return 'won'
  if (g.status === 'lost') return 'lost'
  const line = lastHostLine.value.toLowerCase()
  if (!line) return 'idle'
  if (line.startsWith('hint')) return 'hint'
  if (line === 'yes') return 'yes'
  if (line === 'no') return 'no'
  if (line === 'sometimes') return 'sometimes'
  if (line === 'unsure') return 'unsure'
  return 'idle'
})

const oracleSpeech = computed(() => {
  if (busy.value) {
    return lastAction.value === 'hint'
      ? 'Weaving an arcane clue...'
      : 'Evaluating thy challenge...'
  }
  const g = currentGame.value
  if (!g) return 'Speak thy first question!'
  if (g.status === 'won') return `Huzzah! Thou hast named ${g.answer}!`
  if (g.status === 'lost') return `Out of turns! It was ${g.answer}.`
  const line = lastHostLine.value
  if (!line) return `Thou facest ${g.enemy_name}. Ask thy first question!`
  if (line === 'yes') return 'AYE! (Yes)'
  if (line === 'no') return 'NAY! (No)'
  if (line === 'sometimes') return 'PERHAPS... (Sometimes)'
  if (line === 'unsure') return 'CLOUDED... (Unsure)'
  return line
})

const speechKey = computed(
  () => `${currentGame.value?.id ?? 'none'}-${currentGame.value?.used ?? 0}-${currentGame.value?.history?.length ?? 0}-${busy.value}`,
)

const hintLabel = computed(() => {
  const g = currentGame.value
  if (!g) return 'Hint'
  if (g.hinted) return 'Hint Used'
  if (g.hint_ready) return 'Arcane Hint'
  const needed = Math.max(0, (g.hint_after ?? 10) - g.used)
  return `Hint (${needed} left)`
})

function scrollFeed() {
  nextTick(() => {
    if (feedRef.value) {
      feedRef.value.scrollTop = feedRef.value.scrollHeight
    }
  })
}

function triggerVictoryStrike(answer: string | null, category: string, openModalAfter: boolean) {
  if (modalDelayTimer) clearTimeout(modalDelayTimer)
  activeAttack.value = resolveAttackForSecret(answer, category)
  attackSeq.value += 1
  if (openModalAfter) {
    const reduced =
      import.meta.client &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    modalDelayTimer = setTimeout(() => {
      showWinModal.value = true
    }, reduced ? 150 : 1150)
  }
}

function replayAttack() {
  const g = currentGame.value
  if (!g || g.status !== 'won') return
  triggerVictoryStrike(g.answer, g.category, false)
}

function isConsumableDisabled(itemId: string, qty: number): boolean {
  const g = currentGame.value
  if (busy.value || !g || g.status !== 'playing') return true
  if (qty < 1) return true
  if (g.active_buffs?.[itemId]) return true
  if (itemId === 'elixir_reveal' && g.category_revealed) return true
  if (itemId === 'oracle_scroll' && g.hinted) return true
  return false
}

onMounted(async () => {
  try {
    const queryBiome = typeof route.query.biome === 'string'
      ? (route.query.biome.trim().toLowerCase() as BiomeId)
      : undefined
    const queryDiff = typeof route.query.difficulty === 'string'
      ? (route.query.difficulty.trim().toLowerCase() as Difficulty)
      : undefined

    const [g] = await Promise.all([
      gameStore.loadLatestOrCreate(queryBiome, queryDiff),
      shopStore.fetchInventory(),
    ])
    selectedBiome.value = g.biome || 'dungeon'
    selectedDifficulty.value = g.difficulty || 'easy'
    if (g.status === 'won') {
      activeAttack.value = resolveAttackForSecret(g.answer, g.category)
    }
    scrollFeed()
  } catch (err) {
    pageError.value = extractApiError(err, 'Unable to load quest.')
  }
})

onBeforeUnmount(() => {
  if (modalDelayTimer) clearTimeout(modalDelayTimer)
})

async function handleSelectDifficulty(diff: Difficulty) {
  if (!canChangeDifficulty.value) return
  if (modalDelayTimer) clearTimeout(modalDelayTimer)
  selectedDifficulty.value = diff
  moveError.value = ''
  pageError.value = ''
  lastAction.value = null
  hitCount.value = 0
  activeAttack.value = null
  busy.value = true
  try {
    await gameStore.switchDifficulty(diff, selectedBiome.value)
    moveText.value = ''
    showWinModal.value = false
    scrollFeed()
  } catch (err) {
    pageError.value = extractApiError(err, 'Unable to switch boss difficulty.')
  } finally {
    busy.value = false
  }
}

async function handleNewGame() {
  if (modalDelayTimer) clearTimeout(modalDelayTimer)
  moveError.value = ''
  pageError.value = ''
  lastAction.value = null
  hitCount.value = 0
  activeAttack.value = null
  busy.value = true
  try {
    const created = await gameStore.startNewGame(selectedDifficulty.value, selectedBiome.value)
    selectedBiome.value = created.biome
    selectedDifficulty.value = created.difficulty
    moveText.value = ''
    showWinModal.value = false
    scrollFeed()
  } catch (err) {
    pageError.value = extractApiError(err, 'Unable to start new quest.')
  } finally {
    busy.value = false
  }
}

async function handleSelectGame(gameId: string) {
  if (modalDelayTimer) clearTimeout(modalDelayTimer)
  moveError.value = ''
  lastAction.value = null
  hitCount.value = 0
  busy.value = true
  try {
    const selected = await gameStore.selectGame(gameId)
    selectedBiome.value = selected.biome || 'dungeon'
    selectedDifficulty.value = selected.difficulty || 'easy'
    activeAttack.value =
      selected.status === 'won'
        ? resolveAttackForSecret(selected.answer, selected.category)
        : null
    showWinModal.value = false
    scrollFeed()
  } catch (err) {
    moveError.value = extractApiError(err, 'Unable to load selected quest.')
  } finally {
    busy.value = false
  }
}

async function submitTurn() {
  moveError.value = ''
  const trimmed = moveText.value.trim()
  if (trimmed.length < 2) {
    moveError.value = 'Speak at least 2 characters.'
    return
  }
  lastAction.value = 'ask'
  busy.value = true
  audio.playCast()
  try {
    const prevStatus = currentGame.value?.status
    const updated = await gameStore.askQuestion(trimmed)
    moveText.value = ''
    scrollFeed()
    const score = updated.last_closeness
    if (prevStatus !== 'won' && updated.status === 'won') {
      triggerVictoryStrike(updated.answer, updated.category, true)
    } else if (updated.status === 'lost') {
      activeAttack.value = resolveBossCounterattack(updated.enemy, true, score)
      attackSeq.value += 1
      audio.playDefeat()
    } else {
      const reply = (updated.history[updated.history.length - 1]?.text || '').toLowerCase()
      if (reply === 'yes') {
        hitCount.value += 1
        activeAttack.value = resolveTurnAttack(trimmed, hitCount.value, false, score)
        attackSeq.value += 1
      } else if (reply === 'sometimes') {
        hitCount.value += 1
        activeAttack.value = resolveTurnAttack(trimmed, hitCount.value, true, score)
        attackSeq.value += 1
      } else if (reply === 'no' || reply === 'unsure') {
        activeAttack.value = resolveBossCounterattack(updated.enemy, false, score)
        attackSeq.value += 1
      }
    }
  } catch (err) {
    moveError.value = extractApiError(err, 'Thy move was rejected.')
  } finally {
    busy.value = false
  }
}

async function handleHint() {
  moveError.value = ''
  lastAction.value = 'hint'
  busy.value = true
  try {
    const updated = await gameStore.useHint()
    audio.playHintReveal()
    scrollFeed()
    if (updated.status === 'lost') {
      activeAttack.value = resolveBossCounterattack(updated.enemy, true, updated.last_closeness)
      attackSeq.value += 1
      audio.playDefeat()
    }
  } catch (err) {
    moveError.value = extractApiError(err, 'Unable to summon hint.')
  } finally {
    busy.value = false
  }
}

async function handleUseItem(itemId: string) {
  moveError.value = ''
  busy.value = true
  try {
    await gameStore.useItem(itemId)
    audio.playConsumable()
    if (itemId === 'oracle_scroll') {
      audio.playHintReveal()
    }
    scrollFeed()
  } catch (err) {
    moveError.value = extractApiError(err, 'Unable to use item.')
  } finally {
    busy.value = false
  }
}

function handleEnterKey(e: KeyboardEvent) {
  if (e.isComposing) return
  if (e.key === 'Enter') {
    e.preventDefault()
    void submitTurn()
  }
}
</script>

<template>
  <main class="game-viewport">
    <!-- Left: Quest Log + Boss Picker + Consumable Belt -->
    <aside class="card quest-panel stack" style="gap: 0.7rem" aria-label="Quest Log">
      <div>
        <h2 class="card-title" style="font-size: 1.05rem; margin: 0">Quest Log</h2>
        <span class="muted" style="font-size: 0.74rem">{{ activeRealm.name }}</span>
      </div>

      <!-- Realm Boss Difficulty Selector -->
      <div class="stack" style="gap: 0.35rem">
        <span class="muted" style="font-size: 0.75rem; font-weight: 700">
          Realm Boss ({{ activeRealm.name }})
        </span>
        <div class="difficulty-picker" role="group" aria-label="Select difficulty">
          <button
            type="button"
            class="diff-btn"
            :class="{ 'is-active': selectedDifficulty === 'easy' }"
            :disabled="busy || !canChangeDifficulty"
            @click="handleSelectDifficulty('easy')"
          >
            Easy
            <span style="display: block; font-size: 0.64rem; opacity: 0.85">
              {{ activeRealm.bosses.easy.name }} · 20
            </span>
          </button>
          <button
            type="button"
            class="diff-btn diff-medium"
            :class="{ 'is-active': selectedDifficulty === 'medium' }"
            :disabled="busy || !canChangeDifficulty"
            @click="handleSelectDifficulty('medium')"
          >
            Medium
            <span style="display: block; font-size: 0.64rem; opacity: 0.85">
              {{ activeRealm.bosses.medium.name }} · 15
            </span>
          </button>
          <button
            type="button"
            class="diff-btn diff-hard"
            :class="{ 'is-active': selectedDifficulty === 'hard' }"
            :disabled="busy || !canChangeDifficulty"
            @click="handleSelectDifficulty('hard')"
          >
            Hard
            <span style="display: block; font-size: 0.64rem; opacity: 0.85">
              {{ activeRealm.bosses.hard.name }} · 12
            </span>
          </button>
        </div>
      </div>

      <!-- Mid-Battle Consumable Belt -->
      <div class="stack" style="gap: 0.35rem">
        <div class="between">
          <span class="muted" style="font-size: 0.75rem; font-weight: 700">
            Consumable Belt
          </span>
          <NuxtLink to="/shop" style="font-size: 0.74rem">Restock</NuxtLink>
        </div>
        <div class="consumable-belt">
          <button
            v-for="item in consumables"
            :key="item.id"
            type="button"
            class="consumable-btn"
            :class="{ 'is-active': Boolean(currentGame?.active_buffs?.[item.id]) }"
            :disabled="isConsumableDisabled(item.id, item.quantity)"
            :title="item.effect"
            @click="handleUseItem(item.id)"
          >
            <div class="between" style="width: 100%">
              <strong style="font-size: 0.72rem">{{ item.name.replace('Aegis ', '').replace(' of Time', '') }}</strong>
              <span class="pill" style="padding: 0.05rem 0.38rem; font-size: 0.66rem">
                {{ currentGame?.active_buffs?.[item.id] ? 'Used' : `x${item.quantity}` }}
              </span>
            </div>
          </button>
        </div>
      </div>

      <p class="muted" style="margin: 0; font-size: 0.76rem">
        Quest Archive ({{ gameList.length }})
      </p>

      <div class="quest-list medieval-scroll stack" style="gap: 0.5rem">
        <button
          v-for="item in gameList"
          :key="item.id"
          type="button"
          class="btn btn-ghost between"
          style="width: 100%; justify-content: space-between; text-align: left; padding: 0.55rem 0.7rem"
          :style="
            currentGame && item.id === currentGame.id
              ? 'border-color: #fbbf24; background: rgba(217, 119, 6, 0.2);'
              : ''
          "
          @click="handleSelectGame(item.id)"
        >
          <span>
            <strong style="text-transform: capitalize">
              {{ item.category_revealed || item.status !== 'playing' ? item.category : 'Unknown' }}
            </strong>
            <span class="muted" style="display: block; font-size: 0.74rem">
              {{ item.enemy_name }} · {{ item.used }}/{{ item.max }}
              <template v-if="item.answer"> · {{ item.answer }}</template>
            </span>
          </span>
          <span
            class="pill"
            :class="{
              'pill-accent': item.status === 'won',
              'pill-danger': item.status === 'lost',
            }"
          >
            {{ item.status === 'won' ? `+${item.score}` : item.status }}
          </span>
        </button>
      </div>
    </aside>

    <!-- Center: 2D Indie Arena -->
    <div class="stage-panel">
      <div v-if="pageError" class="alert alert-error" role="alert" style="margin-bottom: 0.75rem">
        {{ pageError }}
      </div>

      <MedievalStage
        v-if="currentGame"
        :biome="currentGame.biome"
        :category="currentGame.category"
        :category-revealed="currentGame.category_revealed"
        :difficulty="currentGame.difficulty"
        :enemy="currentGame.enemy"
        :enemy-name="currentGame.enemy_name"
        :status="currentGame.status"
        :used="currentGame.used"
        :max="currentGame.max"
        :answer="currentGame.answer"
        :player-tag="user?.in_game_id || 'Hero'"
        :armor-id="user?.equipped_armor"
        :sword-id="user?.equipped_sword"
        :pet-id="user?.equipped_pet"
        :mood="oracleMood"
        :speech="oracleSpeech"
        :speech-key="speechKey"
        :busy="busy"
        :attack="activeAttack"
        :attack-seq="attackSeq"
        :closeness="currentGame.last_closeness ?? null"
        :active-buffs="currentGame.active_buffs"
        @new-game="handleNewGame"
      />

      <section v-else class="card" style="flex: 1; display: grid; place-items: center">
        <p class="muted" style="margin: 0">Entering the arena chamber...</p>
      </section>
    </div>

    <!-- Right: Oracle Chronicle & Unified Command Bar -->
    <section
      class="card chat-panel stack"
      style="gap: 0.75rem"
      aria-label="Oracle Chronicle"
    >
      <div class="between">
        <h2 class="card-title" style="font-size: 1.05rem; margin: 0">
          Oracle Chronicle
        </h2>
        <span v-if="currentGame" class="pill">
          {{ currentGame.used }} / {{ currentGame.max }}
        </span>
      </div>

      <div ref="feedRef" class="history-feed medieval-scroll" aria-live="polite">
        <p
          v-if="!currentGame || currentGame.history.length === 0"
          class="muted"
          style="margin: 0"
        >
          The {{ currentGame?.enemy_name || 'Boss' }} awaits thy first question, adventurer...
        </p>
        <div
          v-for="(entry, idx) in currentGame?.history ?? []"
          :key="idx"
          class="msg"
          :class="entry.who === 'you' ? 'msg-you' : 'msg-host'"
        >
          <span class="msg-who">
            {{
              entry.who === 'you'
                ? `@${user?.in_game_id || 'Hero'}`
                : currentGame?.enemy_name || 'Boss'
            }}
          </span>
          <span>{{ entry.text }}</span>
        </div>
      </div>

      <div
        v-if="currentGame?.status === 'won'"
        class="alert alert-success stack"
        style="gap: 0.55rem"
        role="status"
      >
        <div>
          Victory over {{ currentGame.enemy_name }} in {{ currentGame.used }} turn(s)!
          Secret: <strong>{{ currentGame.answer }}</strong> —
          +<strong>{{ currentGame.score }}</strong> Glory &amp;
          +<strong>{{ currentGame.gold_earned }}</strong> Gold
        </div>
        <div class="row">
          <button
            type="button"
            class="btn btn-arcane"
            style="padding: 0.4rem 0.75rem; font-size: 0.82rem"
            @click="replayAttack"
          >
            Replay Strike
          </button>
          <button
            type="button"
            class="btn btn-accent"
            style="padding: 0.4rem 0.75rem; font-size: 0.82rem"
            @click="showWinModal = true"
          >
            Open Chest
          </button>
        </div>
      </div>

      <div
        v-else-if="currentGame?.status === 'lost'"
        class="alert alert-error between"
        role="status"
      >
        <span>
          Out of turns! Secret: <strong>{{ currentGame.answer }}</strong>
          (+{{ currentGame.gold_earned }} consolation Gold).
        </span>
        <button
          type="button"
          class="btn btn-primary"
          style="padding: 0.4rem 0.75rem; font-size: 0.82rem"
          @click="handleNewGame"
        >
          New Quest
        </button>
      </div>

      <div v-if="moveError" class="alert alert-error" role="alert">
        {{ moveError }}
      </div>

      <form
        v-if="currentGame && currentGame.status === 'playing'"
        class="stack"
        style="gap: 0.5rem"
        @submit.prevent="submitTurn"
      >
        <label for="move-input" class="visually-hidden">
          Ask a yes or no question, or name the secret directly
        </label>
        <input
          id="move-input"
          v-model="moveText"
          class="input"
          type="text"
          minlength="2"
          maxlength="200"
          placeholder="Ask a question or name the secret..."
          :disabled="busy"
          required
          @keydown.enter="handleEnterKey"
        />
        <div class="between">
          <button
            type="button"
            class="btn btn-arcane"
            style="padding: 0.55rem 0.85rem; font-size: 0.85rem"
            :disabled="busy || !currentGame.hint_ready"
            @click="handleHint"
          >
            {{ hintLabel }}
          </button>
          <button type="submit" class="btn btn-primary" :disabled="busy">
            {{ busy ? 'Casting...' : 'Speak' }}
          </button>
        </div>
        <p class="muted" style="margin: 0; font-size: 0.76rem">
          Name the secret anytime (e.g. <em>"elephant"</em> or <em>"is it a bike?"</em>) to strike for the win!
        </p>
      </form>
    </section>

    <WinCelebration
      :open="showWinModal"
      :game="currentGame"
      :attack="activeAttack"
      @close="showWinModal = false"
      @play-again="handleNewGame"
    />
  </main>
</template>
