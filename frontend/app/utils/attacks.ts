import type { EnemyKind } from '~/utils/realms'

export type AttackKind =
  | 'fireball'
  | 'arrow'
  | 'sword'
  | 'catapult'
  | 'lightning'
  | 'arcane_lance'
  | 'darkbolt'
  | 'dragonfire'
  | 'hellfire'

export type VfxKind =
  | 'fireball'
  | 'sunfire_arrow'
  | 'holy_sword'
  | 'siege_catapult'
  | 'lightning_bolt'
  | 'arcane_lance'
  | 'bone_throw'
  | 'cursed_hex'
  | 'runic_slam'
  | 'frost_shard'
  | 'venom_dart'
  | 'hellfire_wave'

export type AttackDirection = 'hero-to-mage' | 'mage-to-hero'

export interface AttackMeta {
  kind: AttackKind
  vfx: VfxKind
  direction: AttackDirection
  name: string
  banner: string
  color: string
  rgb: string
  reason: string
  closeness?: number
}

type HeroWeaponKind =
  | 'fireball'
  | 'arrow'
  | 'sword'
  | 'catapult'
  | 'lightning'
  | 'arcane_lance'

const HERO_ATTACK_DEFS: Record<HeroWeaponKind, Omit<AttackMeta, 'direction'>> = {
  lightning: {
    kind: 'lightning',
    vfx: 'lightning_bolt',
    name: 'Lightning Bolt',
    banner: 'LIGHTNING BOLT!',
    color: '#38bdf8',
    rgb: '56, 189, 248',
    reason: 'Conductive electric resonance',
  },
  arrow: {
    kind: 'arrow',
    vfx: 'sunfire_arrow',
    name: 'Sunfire Arrow',
    banner: 'SUNFIRE ARROW!',
    color: '#34d399',
    rgb: '52, 211, 153',
    reason: 'Swift strike against agile prey',
  },
  fireball: {
    kind: 'fireball',
    vfx: 'fireball',
    name: 'Fireball Strike',
    banner: 'FIREBALL STRIKE!',
    color: '#f97316',
    rgb: '249, 115, 22',
    reason: 'Blazing flame of nature & fuel',
  },
  sword: {
    kind: 'sword',
    vfx: 'holy_sword',
    name: 'Holy Sword Slash',
    banner: 'HOLY SWORD SLASH!',
    color: '#e2e8f0',
    rgb: '226, 232, 240',
    reason: 'Keen blade for nimble quarry',
  },
  catapult: {
    kind: 'catapult',
    vfx: 'siege_catapult',
    name: 'Siege Catapult',
    banner: 'SIEGE CATAPULT!',
    color: '#fbbf24',
    rgb: '251, 191, 36',
    reason: 'Heavy siege stone for a mighty target',
  },
  arcane_lance: {
    kind: 'arcane_lance',
    vfx: 'arcane_lance',
    name: 'Arcane Lance',
    banner: 'ARCANE LANCE!',
    color: '#c084fc',
    rgb: '192, 132, 252',
    reason: 'Pure concentrated spellcraft',
  },
}

const SECRET_TO_ATTACK: Record<string, HeroWeaponKind> = {
  smartphone: 'lightning',
  laptop: 'lightning',
  television: 'lightning',
  clock: 'arcane_lance',
  eagle: 'arrow',
  butterfly: 'arrow',
  aeroplane: 'arrow',
  snake: 'arrow',
  fish: 'arrow',
  tree: 'fireball',
  rose: 'fireball',
  banana: 'fireball',
  book: 'arcane_lance',
  car: 'fireball',
  cat: 'sword',
  dog: 'sword',
  bicycle: 'sword',
  umbrella: 'sword',
  elephant: 'catapult',
  chair: 'catapult',
}

const CATEGORY_TO_ATTACK: Record<string, HeroWeaponKind> = {
  electronic: 'lightning',
  animal: 'arrow',
  vehicle: 'fireball',
  plant: 'fireball',
  food: 'fireball',
  furniture: 'catapult',
  object: 'sword',
}

const ROTATION_ORDER: HeroWeaponKind[] = [
  'arrow',
  'sword',
  'fireball',
  'arcane_lance',
  'catapult',
  'lightning',
]

export function resolveAttackForSecret(
  answer: string | null | undefined,
  category?: string | null,
  closeness = 100,
): AttackMeta {
  const key = (answer || '').trim().toLowerCase()
  const cat = (category || '').trim().toLowerCase()
  const kind = SECRET_TO_ATTACK[key] ?? CATEGORY_TO_ATTACK[cat] ?? 'sword'
  return {
    ...HERO_ATTACK_DEFS[kind],
    direction: 'hero-to-mage',
    closeness,
  }
}

export function resolveTurnAttack(
  questionText: string,
  hitCount: number,
  isPerhaps: boolean,
  closeness?: number | null,
): AttackMeta {
  const q = (questionText || '').toLowerCase()
  let kind: HeroWeaponKind | null = null

  if (/\b(electric|electricity|screen|battery|power|light|phone|computer|tv|charge|internet|camera)\b/.test(q)) {
    kind = 'lightning'
  } else if (/\b(fly|wing|wings|bird|sky|swim|water|fast|air|insect|feathers|fin|fins)\b/.test(q)) {
    kind = 'arrow'
  } else if (/\b(magic|spell|read|book|paper|time|clock|ancient|spirit|rune|crystal)\b/.test(q)) {
    kind = 'arcane_lance'
  } else if (/\b(plant|food|eat|hot|fuel|engine|fire|sun|flower|sweet|fruit|leaf|leaves)\b/.test(q)) {
    kind = 'fireball'
  } else if (/\b(big|heavy|giant|four|wood|furniture|sit|land|tall|huge|large)\b/.test(q)) {
    kind = 'catapult'
  } else if (/\b(metal|pet|sharp|hold|carry|ride|small|wheels|fur|legs|handle)\b/.test(q)) {
    kind = 'sword'
  }

  if (!kind) {
    kind = ROTATION_ORDER[Math.max(0, hitCount - 1) % ROTATION_ORDER.length]!
  }

  const score = typeof closeness === 'number' ? closeness : isPerhaps ? 48 : 72
  return {
    ...HERO_ATTACK_DEFS[kind],
    direction: 'hero-to-mage',
    closeness: score,
    reason: isPerhaps
      ? 'Glancing blow — partly true!'
      : score >= 80
        ? 'Blazing critical — razor close to the truth!'
        : 'Direct strike — on the right trail!',
  }
}

const BOSS_COUNTERATTACK_META: Record<
  EnemyKind,
  { kind: AttackKind; vfx: VfxKind; name: string; color: string; rgb: string; hit: string; doom: string }
> = {
  skeleton: {
    kind: 'catapult',
    vfx: 'bone_throw',
    name: 'Bone Throw',
    color: '#e2e8f0',
    rgb: '226, 232, 240',
    hit: 'Off the mark — the Crypt Skeleton hurls jagged bones!',
    doom: 'The Crypt Skeleton seals thy bones in stone',
  },
  shaman: {
    kind: 'darkbolt',
    vfx: 'cursed_hex',
    name: 'Cursed Hex',
    color: '#c084fc',
    rgb: '192, 132, 252',
    hit: 'Off the mark — the Dark Shaman casts a hex!',
    doom: 'The Dark Shaman binds thy spirit',
  },
  guardian: {
    kind: 'hellfire',
    vfx: 'runic_slam',
    name: 'Runic Slam',
    color: '#f59e0b',
    rgb: '245, 158, 11',
    hit: 'Off the mark — the Dungeon Guardian unleashes a Runic Slam!',
    doom: 'The Dungeon Guardian crushes thy quest',
  },
  goblin: {
    kind: 'arrow',
    vfx: 'venom_dart',
    name: 'Poison Dart',
    color: '#34d399',
    rgb: '52, 211, 153',
    hit: 'Off the mark — the Forest Goblin fires a poison dart!',
    doom: 'Venom drops thee in the Whispering Forest',
  },
  dire_wolf: {
    kind: 'sword',
    vfx: 'venom_dart',
    name: 'Shadow Fang',
    color: '#94a3b8',
    rgb: '148, 163, 184',
    hit: 'Off the mark — the Dire Wolf lunges with Shadow Fang!',
    doom: 'The Dire Wolf claims the hunt',
  },
  treant: {
    kind: 'catapult',
    vfx: 'venom_dart',
    name: 'Thorn Barrage',
    color: '#22c55e',
    rgb: '34, 197, 94',
    hit: 'Off the mark — the Ancient Treant hurls thorns!',
    doom: 'Entangled by the Ancient Treant',
  },
  siren: {
    kind: 'darkbolt',
    vfx: 'cursed_hex',
    name: 'Tidal Song',
    color: '#38bdf8',
    rgb: '56, 189, 248',
    hit: 'Off the mark — the River Siren sings a haunting tide!',
    doom: 'Lost beneath Moonlit Lake',
  },
  frost_serpent: {
    kind: 'dragonfire',
    vfx: 'frost_shard',
    name: 'Aqua Fang',
    color: '#22d3ee',
    rgb: '34, 211, 238',
    hit: 'Off the mark — the Frost Serpent strikes!',
    doom: 'Submerged by the Frost Serpent',
  },
  kraken: {
    kind: 'catapult',
    vfx: 'runic_slam',
    name: 'Tidal Crush',
    color: '#0ea5e9',
    rgb: '14, 165, 233',
    hit: 'Off the mark — the Abyssal Kraken slams the pier!',
    doom: 'Dragged into the abyssal depths',
  },
  cursed_knight: {
    kind: 'sword',
    vfx: 'cursed_hex',
    name: 'Spectral Slash',
    color: '#f43f5e',
    rgb: '244, 63, 94',
    hit: 'Off the mark — the Cursed Knight counters with Spectral Slash!',
    doom: 'Cut down in Obsidian Castle',
  },
  warlock: {
    kind: 'darkbolt',
    vfx: 'cursed_hex',
    name: 'Arcane Orb',
    color: '#a855f7',
    rgb: '168, 85, 247',
    hit: 'Off the mark — the Court Warlock fires an Arcane Orb!',
    doom: 'Consumed by castle sorcery',
  },
  shadow_king: {
    kind: 'hellfire',
    vfx: 'hellfire_wave',
    name: 'Royal Execution',
    color: '#e11d48',
    rgb: '225, 29, 72',
    hit: 'Off the mark — the Shadow King decrees Royal Execution!',
    doom: 'Felled before the Obsidian Throne',
  },
  frost_imp: {
    kind: 'arrow',
    vfx: 'frost_shard',
    name: 'Icicle Shard',
    color: '#67e8f9',
    rgb: '103, 232, 249',
    hit: 'Off the mark — the Frost Imp hurls icicle shards!',
    doom: 'Frozen in the Snowy Field',
  },
  ice_yeti: {
    kind: 'catapult',
    vfx: 'runic_slam',
    name: 'Blizzard Smash',
    color: '#bae6fd',
    rgb: '186, 230, 253',
    hit: 'Off the mark — the Ice Yeti triggers a Blizzard Smash!',
    doom: 'Buried beneath glacial snow',
  },
  glacier_wyrm: {
    kind: 'dragonfire',
    vfx: 'frost_shard',
    name: 'Permafrost Breath',
    color: '#38bdf8',
    rgb: '56, 189, 248',
    hit: 'Off the mark — the Glacier Wyrm breathes permafrost!',
    doom: 'Encased in eternal ice',
  },
  scorpion: {
    kind: 'arrow',
    vfx: 'venom_dart',
    name: 'Venom Sting',
    color: '#f59e0b',
    rgb: '245, 158, 11',
    hit: 'Off the mark — the Sand Scorpion strikes with Venom Sting!',
    doom: 'Lost to the Sunscorched Desert',
  },
  mummy: {
    kind: 'darkbolt',
    vfx: 'cursed_hex',
    name: 'Dust Curse',
    color: '#fbbf24',
    rgb: '251, 191, 36',
    hit: 'Off the mark — the Tomb Mummy unleashes Dust Curse!',
    doom: 'Sealed inside the ancient pyramid',
  },
  sphinx: {
    kind: 'dragonfire',
    vfx: 'runic_slam',
    name: 'Solar Beam',
    color: '#fde047',
    rgb: '253, 224, 71',
    hit: 'Off the mark — the Golden Sphinx blazes with Solar Beam!',
    doom: 'Scorched by the riddle of the Sphinx',
  },
  ember_mage: {
    kind: 'darkbolt',
    vfx: 'hellfire_wave',
    name: 'Cinder Bolt',
    color: '#fb923c',
    rgb: '251, 146, 60',
    hit: 'Off the mark — the Ember Mage fires a Cinder Bolt!',
    doom: 'Reduced to ash in Tindirin',
  },
  dragon: {
    kind: 'dragonfire',
    vfx: 'hellfire_wave',
    name: 'Dragonfire Breath',
    color: '#fb923c',
    rgb: '251, 146, 60',
    hit: 'Off the mark — the Crimson Dragon breathes fire!',
    doom: 'The Crimson Dragon scorches thy quest',
  },
  devil: {
    kind: 'hellfire',
    vfx: 'hellfire_wave',
    name: 'Hellfire Trident',
    color: '#f43f5e',
    rgb: '244, 63, 94',
    hit: 'Off the mark — the Abyssal Devil hurls hellfire!',
    doom: 'The Abyssal Devil claims thy soul',
  },
  mage: {
    kind: 'darkbolt',
    vfx: 'cursed_hex',
    name: 'Dark Bolt',
    color: '#c084fc',
    rgb: '192, 132, 252',
    hit: 'Off the mark — the Mage strikes back!',
    doom: 'The dungeon claims thy quest',
  },
}

export function resolveBossCounterattack(
  enemy: EnemyKind | undefined,
  isDefeat: boolean,
  closeness?: number | null,
): AttackMeta {
  const def = BOSS_COUNTERATTACK_META[enemy ?? 'skeleton'] ?? BOSS_COUNTERATTACK_META.skeleton
  const score = isDefeat ? 100 : typeof closeness === 'number' ? closeness : 30
  return {
    kind: def.kind,
    vfx: def.vfx,
    direction: 'mage-to-hero',
    name: def.name,
    banner: isDefeat ? 'QUEST DEFEATED!' : `${def.name.toUpperCase()}!`,
    color: def.color,
    rgb: def.rgb,
    closeness: score,
    reason: isDefeat ? def.doom : def.hit,
  }
}
