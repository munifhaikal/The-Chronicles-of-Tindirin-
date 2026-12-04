export type BiomeId =
  | 'dungeon'
  | 'forest'
  | 'lake'
  | 'castle'
  | 'snowy_field'
  | 'desert'
  | 'tindirin'

export type EnemyKind =
  | 'skeleton'
  | 'shaman'
  | 'guardian'
  | 'goblin'
  | 'dire_wolf'
  | 'treant'
  | 'siren'
  | 'frost_serpent'
  | 'kraken'
  | 'cursed_knight'
  | 'warlock'
  | 'shadow_king'
  | 'frost_imp'
  | 'ice_yeti'
  | 'glacier_wyrm'
  | 'scorpion'
  | 'mummy'
  | 'sphinx'
  | 'ember_mage'
  | 'dragon'
  | 'devil'
  | 'mage'

export interface RealmBossSlot {
  enemy: EnemyKind
  name: string
  attack: string
  turns: number
  baseGold: number
}

export interface RealmMeta {
  id: BiomeId
  name: string
  subtitle: string
  atmosphere: string
  accent: string
  wallHex: string
  floorHex: string
  skyHex: string
  bannerHex: string
  bosses: {
    easy: RealmBossSlot
    medium: RealmBossSlot
    hard: RealmBossSlot
  }
}

export const REALMS: RealmMeta[] = [
  {
    id: 'dungeon',
    name: 'Dungeon',
    subtitle: 'Torchlit Obsidian Vault',
    atmosphere: 'Ancient stone cells, hanging iron chains, and moonlit barred arches.',
    accent: '#a855f7',
    wallHex: '#171217',
    floorHex: '#211813',
    skyHex: '#0b132b',
    bannerHex: '#4c1d95',
    bosses: {
      easy: { enemy: 'skeleton', name: 'Crypt Skeleton', attack: 'Bone Throw', turns: 20, baseGold: 50 },
      medium: { enemy: 'shaman', name: 'Dark Shaman', attack: 'Cursed Hex', turns: 15, baseGold: 100 },
      hard: { enemy: 'guardian', name: 'Dungeon Guardian', attack: 'Runic Slam', turns: 12, baseGold: 175 },
    },
  },
  {
    id: 'forest',
    name: 'Whispering Forest',
    subtitle: 'Emerald Canopy & Fireflies',
    atmosphere: 'Towering mossy oaks, drifting spores, and ancient druidic stones.',
    accent: '#10b981',
    wallHex: '#0c1f17',
    floorHex: '#172818',
    skyHex: '#071a14',
    bannerHex: '#065f46',
    bosses: {
      easy: { enemy: 'goblin', name: 'Forest Goblin', attack: 'Poison Dart', turns: 20, baseGold: 50 },
      medium: { enemy: 'dire_wolf', name: 'Dire Wolf', attack: 'Shadow Fang', turns: 15, baseGold: 100 },
      hard: { enemy: 'treant', name: 'Ancient Treant', attack: 'Thorn Barrage', turns: 12, baseGold: 175 },
    },
  },
  {
    id: 'lake',
    name: 'Moonlit Lake',
    subtitle: 'Silver Ripples & Sunken Ruins',
    atmosphere: 'Misty wooden piers, shimmering tidewaters, and glowing reeds under moonlight.',
    accent: '#38bdf8',
    wallHex: '#0d1b2a',
    floorHex: '#122938',
    skyHex: '#091426',
    bannerHex: '#0369a1',
    bosses: {
      easy: { enemy: 'siren', name: 'River Siren', attack: 'Tidal Song', turns: 20, baseGold: 50 },
      medium: { enemy: 'frost_serpent', name: 'Frost Serpent', attack: 'Aqua Fang', turns: 15, baseGold: 100 },
      hard: { enemy: 'kraken', name: 'Abyssal Kraken', attack: 'Tidal Crush', turns: 12, baseGold: 175 },
    },
  },
  {
    id: 'castle',
    name: 'Obsidian Castle',
    subtitle: 'Throne of Tarnished Steel',
    atmosphere: 'Gothic arched colonnades, crimson tapestries, and stained-glass twilight.',
    accent: '#f43f5e',
    wallHex: '#1d1421',
    floorHex: '#271a24',
    skyHex: '#180d1e',
    bannerHex: '#881337',
    bosses: {
      easy: { enemy: 'cursed_knight', name: 'Cursed Knight', attack: 'Spectral Slash', turns: 20, baseGold: 50 },
      medium: { enemy: 'warlock', name: 'Court Warlock', attack: 'Arcane Orb', turns: 15, baseGold: 100 },
      hard: { enemy: 'shadow_king', name: 'Shadow King', attack: 'Royal Execution', turns: 12, baseGold: 175 },
    },
  },
  {
    id: 'snowy_field',
    name: 'Snowy Field',
    subtitle: 'Glacial Peaks & Aurora Sky',
    atmosphere: 'Frozen pine silhouettes, crystalline drifts, and emerald northern lights.',
    accent: '#67e8f9',
    wallHex: '#132234',
    floorHex: '#263849',
    skyHex: '#0c1c2e',
    bannerHex: '#0e7490',
    bosses: {
      easy: { enemy: 'frost_imp', name: 'Frost Imp', attack: 'Icicle Shard', turns: 20, baseGold: 50 },
      medium: { enemy: 'ice_yeti', name: 'Ice Yeti', attack: 'Blizzard Smash', turns: 15, baseGold: 100 },
      hard: { enemy: 'glacier_wyrm', name: 'Glacier Wyrm', attack: 'Permafrost Breath', turns: 12, baseGold: 175 },
    },
  },
  {
    id: 'desert',
    name: 'Sunscorched Desert',
    subtitle: 'Golden Dunes & Sunken Obelisks',
    atmosphere: 'Carved sandstone pillars, rolling golden dunes, and blazing desert haze.',
    accent: '#fbbf24',
    wallHex: '#2a1d12',
    floorHex: '#432d18',
    skyHex: '#311e0e',
    bannerHex: '#b45309',
    bosses: {
      easy: { enemy: 'scorpion', name: 'Sand Scorpion', attack: 'Venom Sting', turns: 20, baseGold: 50 },
      medium: { enemy: 'mummy', name: 'Tomb Mummy', attack: 'Dust Curse', turns: 15, baseGold: 100 },
      hard: { enemy: 'sphinx', name: 'Golden Sphinx', attack: 'Solar Beam', turns: 12, baseGold: 175 },
    },
  },
  {
    id: 'tindirin',
    name: 'Tindirin',
    subtitle: 'Volcanic Heart of the Realm',
    atmosphere: 'Basalt spires, molten magma rivers, and the ember throne of ancient legends.',
    accent: '#f97316',
    wallHex: '#221012',
    floorHex: '#2e1513',
    skyHex: '#18090a',
    bannerHex: '#9a3412',
    bosses: {
      easy: { enemy: 'ember_mage', name: 'Ember Mage', attack: 'Cinder Bolt', turns: 20, baseGold: 50 },
      medium: { enemy: 'dragon', name: 'Crimson Dragon', attack: 'Dragonfire Breath', turns: 15, baseGold: 100 },
      hard: { enemy: 'devil', name: 'Abyssal Devil', attack: 'Hellfire Trident', turns: 12, baseGold: 175 },
    },
  },
]

export const REALMS_BY_ID: Record<BiomeId, RealmMeta> = Object.fromEntries(
  REALMS.map((r) => [r.id, r]),
) as Record<BiomeId, RealmMeta>

export function getRealm(biome?: string | null): RealmMeta {
  const key = (biome || 'dungeon').trim().toLowerCase() as BiomeId
  return REALMS_BY_ID[key] ?? REALMS[0]!
}
