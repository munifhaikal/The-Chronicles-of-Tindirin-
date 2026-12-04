<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { onClickOutside } from '@vueuse/core'
import { getRankTitle } from '~/utils/ranks'

const authStore = useAuthStore()
const setupStore = useSetupStore()
const audioStore = useAudioStore()
const { user, stats } = storeToRefs(authStore)
const { muted, volume } = storeToRefs(audioStore)

const menuOpen = ref(false)
const menuRef = ref<HTMLElement | null>(null)

const rankMeta = computed(() =>
  getRankTitle(stats.value?.rank, stats.value?.total_score),
)

onClickOutside(menuRef, () => {
  menuOpen.value = false
})

function closeMenu() {
  menuOpen.value = false
}

function openSettings() {
  closeMenu()
  setupStore.openModal()
}

function handleLogout() {
  closeMenu()
  void authStore.logout()
}

onMounted(() => {
  audioStore.hydrate()
})
</script>

<template>
  <header class="topnav">
    <div class="topnav-inner">
      <NuxtLink to="/" class="brand">
        <span>Chronicles of Tindirin</span>
      </NuxtLink>

      <nav class="nav-links" aria-label="Primary navigation">
        <NuxtLink to="/" class="nav-link">Home</NuxtLink>
        <NuxtLink to="/play" class="nav-link">Quest</NuxtLink>
        <NuxtLink to="/map" class="nav-link">World Map</NuxtLink>
        <NuxtLink to="/shop" class="nav-link">Shop</NuxtLink>
        <NuxtLink to="/inventory" class="nav-link">Armory</NuxtLink>
        <NuxtLink to="/leaderboard" class="nav-link">Champions</NuxtLink>
      </nav>

      <div v-if="user" class="row" style="gap: 0.55rem">
        <span class="pill pill-gold">
          <strong>{{ user.gold }}</strong> Gold
        </span>

        <div class="row" style="gap: 0.35rem; flex-wrap: nowrap">
          <button
            type="button"
            class="btn btn-ghost"
            style="padding: 0.38rem 0.58rem; font-size: 0.78rem"
            :aria-label="muted ? 'Unmute audio' : 'Mute audio'"
            :title="muted ? 'Unmute SFX' : 'Mute SFX'"
            @click="audioStore.toggleMute()"
          >
            {{ muted ? '🔇' : '🔊' }}
          </button>
          <input
            v-if="!muted"
            type="range"
            min="0"
            max="1"
            step="0.05"
            :value="volume"
            aria-label="Sound effects volume"
            title="SFX Volume"
            style="width: 54px; accent-color: #fbbf24; cursor: pointer"
            @input="audioStore.setVolume(Number(($event.target as HTMLInputElement).value))"
          >
        </div>

        <!-- Spartan Face Profile Dropdown -->
        <div ref="menuRef" class="profile-menu-wrap" @keydown.escape="closeMenu">
          <button
            type="button"
            class="spartan-trigger"
            :aria-expanded="menuOpen"
            aria-haspopup="menu"
            aria-label="Hero profile, settings, and leave dungeon menu"
            @click="menuOpen = !menuOpen"
          >
            <!-- Pixel Spartan Helmet Icon -->
            <svg
              width="28"
              height="28"
              viewBox="0 0 16 16"
              shape-rendering="crispEdges"
              aria-hidden="true"
            >
              <!-- Crimson Crest Plume -->
              <rect x="5" y="0" width="7" height="2" fill="#dc2626" />
              <rect x="4" y="2" width="8" height="2" fill="#ef4444" />
              <rect x="11" y="2" width="2" height="3" fill="#991b1b" />
              <!-- Bronze-Gold Corinthian Helm -->
              <rect x="4" y="4" width="8" height="2" fill="#fbbf24" />
              <rect x="3" y="6" width="10" height="7" fill="#d97706" />
              <rect x="4" y="5" width="6" height="1" fill="#fef08a" />
              <!-- Dark T-Visor & Glowing Eyes -->
              <rect x="4" y="8" width="8" height="2" fill="#0f0a07" />
              <rect x="7" y="10" width="2" height="4" fill="#0f0a07" />
              <rect x="5" y="8" width="2" height="1" fill="#fde047" />
              <rect x="9" y="8" width="2" height="1" fill="#fde047" />
              <!-- Cheek Guards -->
              <rect x="4" y="10" width="3" height="4" fill="#b45309" />
              <rect x="9" y="10" width="3" height="4" fill="#b45309" />
            </svg>
            <span class="spartan-label">@{{ user.in_game_id }}</span>
            <span class="muted" style="font-size: 0.7rem" aria-hidden="true">{{ menuOpen ? '▲' : '▼' }}</span>
          </button>

          <div v-if="menuOpen" class="profile-dropdown" role="menu">
            <div class="profile-dropdown-header">
              <div style="font-weight: 800; color: var(--parchment)">
                {{ user.username }}
              </div>
              <div class="between" style="gap: 0.4rem; margin-top: 0.2rem">
                <span class="muted" style="font-size: 0.76rem">@{{ user.in_game_id }}</span>
                <span :class="rankMeta.badgeClass" style="font-size: 0.7rem; padding: 0.14rem 0.48rem">
                  {{ rankMeta.title }}
                </span>
              </div>
            </div>

            <NuxtLink
              to="/profile"
              class="btn btn-ghost"
              role="menuitem"
              style="width: 100%; justify-content: flex-start; padding: 0.5rem 0.75rem; font-size: 0.85rem"
              @click="closeMenu"
            >
              Hero Sheet
            </NuxtLink>

            <button
              type="button"
              class="btn btn-ghost"
              role="menuitem"
              style="width: 100%; justify-content: flex-start; padding: 0.5rem 0.75rem; font-size: 0.85rem"
              @click="openSettings"
            >
              Settings (API Key & Email)
            </button>

            <button
              type="button"
              class="btn btn-danger"
              role="menuitem"
              style="width: 100%; justify-content: center; padding: 0.52rem 0.75rem; font-size: 0.85rem"
              @click="handleLogout"
            >
              Leave Dungeon
            </button>
          </div>
        </div>
      </div>
    </div>
  </header>
</template>
