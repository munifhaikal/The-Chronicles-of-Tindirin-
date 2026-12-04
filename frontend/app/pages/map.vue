<script setup lang="ts">
import type { Difficulty } from '~/stores/game'
import { REALMS, type BiomeId } from '~/utils/realms'

useHead({ title: 'World Map' })

const selectedDiffByRealm = reactive<Record<BiomeId, Difficulty>>({
  dungeon: 'easy',
  forest: 'easy',
  lake: 'easy',
  castle: 'easy',
  snowy_field: 'easy',
  desert: 'easy',
  tindirin: 'easy',
})

async function embark(biome: BiomeId) {
  await navigateTo({
    path: '/play',
    query: { biome, difficulty: selectedDiffByRealm[biome] },
  })
}
</script>

<template>
  <main class="page-shell stack" style="gap: 1.25rem">
    <section class="card between" style="flex-wrap: wrap; gap: 0.75rem">
      <div>
        <h1 class="card-title font-medieval" style="margin: 0; font-size: 1.55rem">
          World Map — 7 Realms of Tindirin
        </h1>
        <p class="muted" style="margin: 0.25rem 0 0">
          Choose a realm and boss difficulty (21 unique guardians across 7 realms).
        </p>
      </div>
      <NuxtLink to="/play" class="btn btn-ghost">Resume Active Quest</NuxtLink>
    </section>

    <section class="rpg-card-grid" style="grid-template-columns: repeat(auto-fill, minmax(310px, 1fr))">
      <article
        v-for="realm in REALMS"
        :key="realm.id"
        class="realm-card"
        :style="{ borderColor: realm.accent }"
      >
        <div class="stack" style="gap: 0.4rem">
          <div class="between">
            <span class="pill font-pixel" :style="{ fontSize: '0.58rem', borderColor: realm.accent, color: realm.accent }">
              {{ realm.subtitle }}
            </span>
          </div>
          <h2 class="font-medieval" style="margin: 0; font-size: 1.3rem; color: #fef3c7">
            {{ realm.name }}
          </h2>
          <p class="muted" style="margin: 0; font-size: 0.84rem">
            {{ realm.atmosphere }}
          </p>
        </div>

        <div class="stack" style="gap: 0.35rem; font-size: 0.82rem">
          <div
            v-for="tier in (['easy', 'medium', 'hard'] as const)"
            :key="tier"
            class="stat-box between"
            style="padding: 0.45rem 0.65rem; cursor: pointer"
            :style="
              selectedDiffByRealm[realm.id] === tier
                ? { borderColor: realm.accent, background: 'rgba(255,255,255,0.06)' }
                : undefined
            "
            @click="selectedDiffByRealm[realm.id] = tier"
          >
            <div>
              <strong style="text-transform: capitalize">{{ tier }}:</strong>
              {{ realm.bosses[tier].name }}
              <span class="muted" style="display: block; font-size: 0.72rem">
                {{ realm.bosses[tier].attack }} · {{ realm.bosses[tier].turns }} turns
              </span>
            </div>
            <span class="pill pill-gold">+{{ realm.bosses[tier].baseGold }}g</span>
          </div>
        </div>

        <button
          type="button"
          class="btn btn-primary"
          @click="embark(realm.id)"
        >
          Embark ({{ realm.bosses[selectedDiffByRealm[realm.id]].name }})
        </button>
      </article>
    </section>
  </main>
</template>
