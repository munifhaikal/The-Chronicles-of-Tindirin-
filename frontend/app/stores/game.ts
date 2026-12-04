import { defineStore } from 'pinia'
import type { BiomeId, EnemyKind } from '~/utils/realms'

export type Difficulty = 'easy' | 'medium' | 'hard'

export interface HistoryLine {
  who: 'you' | 'host'
  text: string
  closeness?: number
}

export interface GameView {
  id: string
  biome: BiomeId
  category: string
  category_revealed?: boolean
  difficulty: Difficulty
  enemy: EnemyKind
  enemy_name: string
  history: HistoryLine[]
  used: number
  max: number
  hint_after?: number
  status: 'playing' | 'won' | 'lost'
  hinted: boolean
  hint_ready: boolean
  score: number
  gold_earned: number
  active_buffs?: Record<string, boolean>
  last_closeness?: number | null
  answer: string | null
  created_at: string | null
  updated_at: string | null
  finished_at: string | null
}

export interface GameSummary {
  id: string
  biome: BiomeId
  category: string
  category_revealed?: boolean
  difficulty: Difficulty
  enemy: EnemyKind
  enemy_name: string
  used: number
  max: number
  status: 'playing' | 'won' | 'lost'
  score: number
  gold_earned?: number
  answer: string | null
  created_at: string | null
  updated_at: string | null
}

export const useGameStore = defineStore('game', () => {
  const { apiFetch } = useApi()

  const currentGame = ref<GameView | null>(null)
  const gameList = ref<GameSummary[]>([])

  function resetLocal() {
    currentGame.value = null
    gameList.value = []
  }

  async function syncPostBattleRewards(updated: GameView) {
    if (updated.status !== 'playing') {
      const authStore = useAuthStore()
      await authStore.fetchMe()
    }
  }

  async function refreshList(): Promise<void> {
    const res = await apiFetch<{ games: GameSummary[] }>('/games')
    gameList.value = res.games
  }

  async function loadLatestOrCreate(
    biome?: BiomeId,
    difficulty?: Difficulty,
  ): Promise<GameView> {
    if (biome || difficulty) {
      return await startNewGame(difficulty || 'easy', biome || 'dungeon')
    }
    const latest = await apiFetch<GameView | null>('/games/latest')
    if (latest) {
      currentGame.value = latest
      await refreshList()
      return latest
    }
    return await startNewGame('easy', 'dungeon')
  }

  async function startNewGame(
    difficulty: Difficulty = 'easy',
    biome: BiomeId = 'dungeon',
  ): Promise<GameView> {
    const created = await apiFetch<GameView>('/games', {
      method: 'POST',
      body: { difficulty, biome },
    })
    currentGame.value = created
    await refreshList()
    return created
  }

  async function switchDifficulty(
    difficulty: Difficulty,
    biome?: BiomeId,
  ): Promise<GameView> {
    const g = currentGame.value
    const targetBiome = biome || g?.biome || 'dungeon'
    if (g && g.status === 'playing' && g.used === 0) {
      const updated = await apiFetch<GameView>(`/games/${g.id}/difficulty`, {
        method: 'PATCH',
        body: { difficulty, biome: targetBiome },
      })
      currentGame.value = updated
      await refreshList()
      return updated
    }
    return await startNewGame(difficulty, targetBiome)
  }

  async function selectGame(gameId: string): Promise<GameView> {
    const loaded = await apiFetch<GameView>(`/games/${gameId}`)
    currentGame.value = loaded
    return loaded
  }

  async function askQuestion(text: string): Promise<GameView> {
    const id = currentGame.value?.id
    if (!id) throw new Error('No active game.')
    const updated = await apiFetch<GameView>(`/games/${id}/ask`, {
      method: 'POST',
      body: { text },
    })
    currentGame.value = updated
    await refreshList()
    await syncPostBattleRewards(updated)
    return updated
  }

  async function makeGuess(text: string): Promise<GameView> {
    const id = currentGame.value?.id
    if (!id) throw new Error('No active game.')
    const updated = await apiFetch<GameView>(`/games/${id}/guess`, {
      method: 'POST',
      body: { text },
    })
    currentGame.value = updated
    await refreshList()
    await syncPostBattleRewards(updated)
    return updated
  }

  async function useHint(): Promise<GameView> {
    const id = currentGame.value?.id
    if (!id) throw new Error('No active game.')
    const updated = await apiFetch<GameView>(`/games/${id}/hint`, {
      method: 'POST',
    })
    currentGame.value = updated
    await refreshList()
    await syncPostBattleRewards(updated)
    return updated
  }

  async function useItem(itemId: string): Promise<GameView> {
    const id = currentGame.value?.id
    if (!id) throw new Error('No active game.')
    const res = await apiFetch<{
      game: GameView
      item_id: string
      remaining_quantity: number
    }>(`/games/${id}/use-item`, {
      method: 'POST',
      body: { item_id: itemId },
    })
    currentGame.value = res.game
    const shopStore = useShopStore()
    shopStore.setConsumableQty(res.item_id, res.remaining_quantity)
    await refreshList()
    return res.game
  }

  return {
    currentGame,
    gameList,
    resetLocal,
    refreshList,
    loadLatestOrCreate,
    startNewGame,
    switchDifficulty,
    selectGame,
    askQuestion,
    makeGuess,
    useHint,
    useItem,
  }
})
