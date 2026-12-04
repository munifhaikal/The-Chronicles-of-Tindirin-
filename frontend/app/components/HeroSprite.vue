<script setup lang="ts">
const KNOWN_ARMORS = new Set([
  'iron_plate',
  'emerald_cloak',
  'royal_paladin',
  'shadow_vestments',
  'dragonbone_aegis',
])

const KNOWN_PETS = new Set([
  'ember_fox',
  'crystal_owl',
  'baby_dragon',
  'phoenix_chick',
])

const props = withDefaults(
  defineProps<{
    armorId?: string
    swordId?: string
    petId?: string
    size?: 'sm' | 'md' | 'lg'
    active?: boolean
    attacking?: boolean
    buffActive?: boolean
  }>(),
  {
    armorId: 'iron_plate',
    swordId: 'steel_broadsword',
    petId: 'none',
    size: 'md',
    active: false,
    attacking: false,
    buffActive: false,
  },
)

const heroSheetUrl = computed(() => {
  const key = props.armorId && KNOWN_ARMORS.has(props.armorId) ? props.armorId : 'iron_plate'
  return `/sprites/hero/${key}.png`
})

const petSheetUrl = computed(() => {
  if (!props.petId || props.petId === 'none' || !KNOWN_PETS.has(props.petId)) {
    return null
  }
  return `/sprites/pets/${props.petId}.png`
})

const swordGlowFilter = computed(() => {
  switch (props.swordId) {
    case 'elven_blade':
      return 'drop-shadow(0 0 8px rgba(52, 211, 153, 0.55))'
    case 'sunfire_greatsword':
      return 'drop-shadow(0 0 9px rgba(249, 115, 22, 0.65))'
    case 'frostbite_claymore':
      return 'drop-shadow(0 0 9px rgba(56, 189, 248, 0.65))'
    case 'voidbreaker_blade':
      return 'drop-shadow(0 0 10px rgba(168, 85, 247, 0.7))'
    default:
      return 'none'
  }
})

const heroPxSize = computed(() => {
  if (props.size === 'lg') return 168
  if (props.size === 'sm') return 96
  return 132
})

const petPxSize = computed(() => {
  if (props.size === 'lg') return 76
  if (props.size === 'sm') return 48
  return 60
})
</script>

<template>
  <div
    class="row"
    style="align-items: flex-end; gap: 0.25rem; position: relative"
    :class="{
      'sprite-hero-active': active && !attacking,
      'hero-buff-aura': buffActive,
    }"
  >
    <div
      v-if="petSheetUrl"
      class="px-sprite px-pet-idle"
      :style="{
        width: `${petPxSize}px`,
        height: `${petPxSize}px`,
        backgroundImage: `url(${petSheetUrl})`,
      }"
      aria-hidden="true"
    />

    <div
      class="px-sprite"
      :class="attacking ? 'px-strip-atk' : 'px-strip-idle'"
      :style="{
        width: `${heroPxSize}px`,
        height: `${heroPxSize}px`,
        backgroundImage: `url(${heroSheetUrl})`,
        filter: swordGlowFilter,
      }"
      aria-hidden="true"
    />
  </div>
</template>
