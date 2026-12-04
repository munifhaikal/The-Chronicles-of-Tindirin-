import { defineStore } from 'pinia'
import type { LoadoutBonuses, UserProfile } from '~/stores/auth'

export type CatalogCategory = 'armor' | 'sword' | 'pet' | 'consumable'

export interface CatalogItem {
  id: string
  name: string
  category: CatalogCategory
  cost: number
  is_default: boolean
  visual: string
  effect: string
  extra_turns: number
  hint_reduction: number
  gold_bonus_pct: number
  owned?: boolean
  quantity?: number
  equipped?: boolean
  can_afford?: boolean
}

export interface ConsumableItem extends CatalogItem {
  quantity: number
}

export interface EquippedLoadout {
  armor: string
  sword: string
  pet: string
}

export interface InventorySnapshot {
  gold: number
  equipped: EquippedLoadout
  bonuses: LoadoutBonuses
  owned_gear: {
    armor: CatalogItem[]
    sword: CatalogItem[]
    pet: CatalogItem[]
  }
  consumables: ConsumableItem[]
}

export interface ShopSnapshot {
  gold: number
  equipped: EquippedLoadout
  bonuses: LoadoutBonuses
  items: CatalogItem[]
}

export const useShopStore = defineStore('shop', () => {
  const { apiFetch } = useApi()

  const items = ref<CatalogItem[]>([])
  const ownedGear = ref<{ armor: CatalogItem[]; sword: CatalogItem[]; pet: CatalogItem[] }>({
    armor: [],
    sword: [],
    pet: [],
  })
  const consumables = ref<ConsumableItem[]>([])
  const equipped = ref<EquippedLoadout>({
    armor: 'iron_plate',
    sword: 'steel_broadsword',
    pet: 'none',
  })
  const bonuses = ref<LoadoutBonuses>({
    extra_turns: 0,
    hint_reduction: 0,
    gold_bonus_pct: 0,
  })
  const loading = ref(false)
  const loadedInventory = ref(false)

  function resetLocal() {
    items.value = []
    ownedGear.value = { armor: [], sword: [], pet: [] }
    consumables.value = []
    loadedInventory.value = false
  }

  function applyInventorySnapshot(inv: InventorySnapshot) {
    ownedGear.value = inv.owned_gear
    consumables.value = inv.consumables
    equipped.value = inv.equipped
    bonuses.value = inv.bonuses
    loadedInventory.value = true
    const authStore = useAuthStore()
    authStore.setGold(inv.gold)
  }

  async function fetchShop(): Promise<ShopSnapshot> {
    loading.value = true
    try {
      const res = await apiFetch<ShopSnapshot>('/shop')
      items.value = res.items
      equipped.value = res.equipped
      bonuses.value = res.bonuses
      const authStore = useAuthStore()
      authStore.setGold(res.gold)
      return res
    } finally {
      loading.value = false
    }
  }

  async function fetchInventory(): Promise<InventorySnapshot> {
    loading.value = true
    try {
      const res = await apiFetch<InventorySnapshot>('/inventory')
      applyInventorySnapshot(res)
      return res
    } finally {
      loading.value = false
    }
  }

  async function buyItem(itemId: string, quantity = 1) {
    const res = await apiFetch<{
      gold: number
      item: CatalogItem
      purchased_quantity: number
      quantity: number
      inventory: InventorySnapshot
    }>('/shop/buy', {
      method: 'POST',
      body: { item_id: itemId, quantity },
    })
    applyInventorySnapshot(res.inventory)
    await fetchShop()
    return res
  }

  async function equipItem(itemId: string) {
    const res = await apiFetch<{
      equipped: EquippedLoadout
      bonuses: LoadoutBonuses
      user: UserProfile
    }>('/inventory/equip', {
      method: 'POST',
      body: { item_id: itemId },
    })
    equipped.value = res.equipped
    bonuses.value = res.bonuses
    const authStore = useAuthStore()
    authStore.syncUser(res.user)
    items.value = items.value.map((item) => {
      if (item.category === 'consumable') return item
      return {
        ...item,
        equipped: res.equipped[item.category as keyof EquippedLoadout] === item.id,
      }
    })
    for (const slot of ['armor', 'sword', 'pet'] as const) {
      ownedGear.value[slot] = ownedGear.value[slot].map((item) => ({
        ...item,
        equipped: res.equipped[slot] === item.id,
      }))
    }
    return res
  }

  function setConsumableQty(itemId: string, remainingQuantity: number) {
    consumables.value = consumables.value.map((c) =>
      c.id === itemId ? { ...c, quantity: remainingQuantity } : c,
    )
    items.value = items.value.map((item) =>
      item.id === itemId ? { ...item, quantity: remainingQuantity } : item,
    )
  }

  return {
    items,
    ownedGear,
    consumables,
    equipped,
    bonuses,
    loading,
    loadedInventory,
    resetLocal,
    fetchShop,
    fetchInventory,
    buyItem,
    equipItem,
    setConsumableQty,
  }
})
