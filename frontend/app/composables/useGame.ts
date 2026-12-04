import { storeToRefs } from 'pinia'

export function useGame() {
  const store = useGameStore()
  const { currentGame, gameList } = storeToRefs(store)

  return {
    currentGame,
    gameList,
    refreshList: store.refreshList,
    loadLatestOrCreate: store.loadLatestOrCreate,
    startNewGame: store.startNewGame,
    switchDifficulty: store.switchDifficulty,
    selectGame: store.selectGame,
    askQuestion: store.askQuestion,
    makeGuess: store.makeGuess,
    useHint: store.useHint,
    useItem: store.useItem,
  }
}
