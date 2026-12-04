<template>
  <main class="page-shell stack">
    <section class="card stack">
      <div class="between">
        <div>
          <h1 id="leaderboard-caption" class="card-title">Hall of Champions</h1>
          <p class="muted" style="margin: 0">
            Ranked by total gold earned, victories, and fastest solves.
          </p>
        </div>
        <div class="row">
          <span v-if="myRank" :class="myTitleMeta.badgeClass">
            Your Rank: #{{ myRank }} · {{ myTitleMeta.title }}
          </span>
          <button type="button" class="btn btn-ghost" :disabled="loading" @click="load">
            {{ loading ? 'Refreshing...' : 'Refresh' }}
          </button>
        </div>
      </div>

      <div v-if="errorMsg" class="alert alert-error" role="alert">
        {{ errorMsg }}
      </div>

      <!-- Top 3 Podium -->
      <div v-if="topThree.length > 0" class="stats-grid">
        <div
          v-for="player in topThree"
          :key="player.in_game_id"
          class="stat-box"
          :style="
            player.in_game_id === myInGameId
              ? 'border-color: rgba(129, 140, 248, 0.7); background: rgba(99, 102, 241, 0.14);'
              : ''
          "
        >
          <div class="between">
            <span class="pill" :class="player.rank === 1 ? 'pill-warn' : 'pill-accent'">
              #{{ player.rank }}
            </span>
            <span :class="getRankTitle(player.rank, player.total_score).badgeClass">
              {{ getRankTitle(player.rank, player.total_score).title }}
            </span>
          </div>
          <div class="stat-value" style="font-size: 1.15rem; margin-top: 0.6rem">
            {{ player.username }}
            <span class="muted" style="font-size: 0.78rem; font-weight: 600">
              @{{ player.in_game_id }}
            </span>
          </div>
          <div class="muted" style="font-size: 0.85rem; margin-top: 0.25rem">
            <strong>{{ player.total_score }}</strong> gold · {{ player.wins }} win(s)
          </div>
        </div>
      </div>

      <!-- Responsive Accessible Leaderboard Table -->
      <div
        tabindex="0"
        role="region"
        aria-labelledby="leaderboard-caption"
        class="table-wrapper medieval-scroll"
      >
        <table
          style="
            --label-2: 'Title';
            --label-3: 'Hero';
            --label-4: 'In-Game ID';
            --label-5: 'Wins';
            --label-6: 'Quests';
            --label-7: 'Win Rate';
            --label-8: 'Best Turns';
            --label-9: 'Gold';
          "
        >
          <thead>
            <tr>
              <th>Rank</th>
              <th>Title</th>
              <th>Hero</th>
              <th>In-Game ID</th>
              <th>Wins</th>
              <th>Quests</th>
              <th>Win Rate</th>
              <th>Best Turns</th>
              <th>Gold</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="entries.length === 0">
              <td colspan="9" class="muted">No champions yet.</td>
            </tr>
            <tr
              v-for="row in entries"
              :key="row.in_game_id"
              :class="{ 'is-me': row.in_game_id === myInGameId }"
            >
              <th scope="row">#{{ row.rank }}</th>
              <td>
                <span :class="getRankTitle(row.rank, row.total_score).badgeClass">
                  {{ getRankTitle(row.rank, row.total_score).title }}
                </span>
              </td>
              <td>
                <strong>{{ row.username }}</strong>
                <span v-if="row.in_game_id === myInGameId" class="pill pill-accent" style="margin-left: 0.4rem">
                  You
                </span>
              </td>
              <td>@{{ row.in_game_id }}</td>
              <td>{{ row.wins }}</td>
              <td>{{ row.games_played }}</td>
              <td>{{ row.win_rate }}%</td>
              <td>{{ row.best_turns ?? '—' }}</td>
              <td><strong>{{ row.total_score }}</strong></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </main>
</template>

<script setup lang="ts">
import { getRankTitle } from '~/utils/ranks'

useHead({ title: 'Hall of Champions' })

interface LeaderboardEntry {
  rank: number
  in_game_id: string
  username: string
  games_played: number
  wins: number
  win_rate: number
  best_turns: number | null
  total_score: number
}

const { apiFetch } = useApi()
const entries = ref<LeaderboardEntry[]>([])
const myRank = ref<number | null>(null)
const myInGameId = ref('')
const loading = ref(false)
const errorMsg = ref('')

const topThree = computed(() => entries.value.slice(0, 3))
const myTitleMeta = computed(() => {
  const mine = entries.value.find((e) => e.in_game_id === myInGameId.value)
  return getRankTitle(mine?.rank ?? myRank.value, mine?.total_score ?? 0)
})

async function load() {
  loading.value = true
  errorMsg.value = ''
  try {
    const res = await apiFetch<{
      entries: LeaderboardEntry[]
      my_rank: number | null
      my_in_game_id: string
    }>('/leaderboard')
    entries.value = res.entries
    myRank.value = res.my_rank
    myInGameId.value = res.my_in_game_id
  } catch (err) {
    errorMsg.value = extractApiError(err, 'Unable to load leaderboard.')
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>
