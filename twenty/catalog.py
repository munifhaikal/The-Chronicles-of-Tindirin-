"""Server-authoritative RPG catalog: Armor, Swords, Pets, Consumables, Biomes, and Gold formulas."""

from typing import Literal

SlotCategory = Literal["armor", "sword", "pet", "consumable"]

DEFAULT_EQUIPPED: dict[str, str] = {
    "armor": "iron_plate",
    "sword": "steel_broadsword",
    "pet": "none",
}

DEFAULT_STARTING_GOLD = 100
LOSS_CONSOLATION_GOLD = 10
BASE_WIN_GOLD: dict[str, int] = {
    "easy": 50,
    "medium": 100,
    "hard": 175,
}
MIDAS_CHARM_BONUS_PCT = 0.50
HOURGLASS_EXTRA_TURNS = 3

VALID_BIOMES = {
    "dungeon",
    "forest",
    "lake",
    "castle",
    "snowy_field",
    "desert",
    "tindirin",
}

BIOME_BOSSES: dict[str, dict[str, dict[str, str]]] = {
    "dungeon": {
        "easy": {"enemy": "skeleton", "enemy_name": "Crypt Skeleton"},
        "medium": {"enemy": "shaman", "enemy_name": "Dark Shaman"},
        "hard": {"enemy": "guardian", "enemy_name": "Dungeon Guardian"},
    },
    "forest": {
        "easy": {"enemy": "goblin", "enemy_name": "Forest Goblin"},
        "medium": {"enemy": "dire_wolf", "enemy_name": "Dire Wolf"},
        "hard": {"enemy": "treant", "enemy_name": "Ancient Treant"},
    },
    "lake": {
        "easy": {"enemy": "siren", "enemy_name": "River Siren"},
        "medium": {"enemy": "frost_serpent", "enemy_name": "Frost Serpent"},
        "hard": {"enemy": "kraken", "enemy_name": "Abyssal Kraken"},
    },
    "castle": {
        "easy": {"enemy": "cursed_knight", "enemy_name": "Cursed Knight"},
        "medium": {"enemy": "warlock", "enemy_name": "Court Warlock"},
        "hard": {"enemy": "shadow_king", "enemy_name": "Shadow King"},
    },
    "snowy_field": {
        "easy": {"enemy": "frost_imp", "enemy_name": "Frost Imp"},
        "medium": {"enemy": "ice_yeti", "enemy_name": "Ice Yeti"},
        "hard": {"enemy": "glacier_wyrm", "enemy_name": "Glacier Wyrm"},
    },
    "desert": {
        "easy": {"enemy": "scorpion", "enemy_name": "Sand Scorpion"},
        "medium": {"enemy": "mummy", "enemy_name": "Tomb Mummy"},
        "hard": {"enemy": "sphinx", "enemy_name": "Golden Sphinx"},
    },
    "tindirin": {
        "easy": {"enemy": "ember_mage", "enemy_name": "Ember Mage"},
        "medium": {"enemy": "dragon", "enemy_name": "Crimson Dragon"},
        "hard": {"enemy": "devil", "enemy_name": "Abyssal Devil"},
    },
}

ARMORS: list[dict] = [
    {
        "id": "iron_plate",
        "name": "Iron Plate",
        "category": "armor",
        "cost": 0,
        "is_default": True,
        "visual": "Classic steel chestplate and crimson cape",
        "effect": "Standard baseline stats",
        "extra_turns": 0,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.0,
    },
    {
        "id": "emerald_cloak",
        "name": "Emerald Ranger Cloak",
        "category": "armor",
        "cost": 150,
        "is_default": False,
        "visual": "Forest-green hooded mantle and leather pauldrons",
        "effect": "+10% Gold earned per quest",
        "extra_turns": 0,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.10,
    },
    {
        "id": "royal_paladin",
        "name": "Royal Paladin Plate",
        "category": "armor",
        "cost": 350,
        "is_default": False,
        "visual": "Gilded silver plate and white-gold banner cloak",
        "effect": "+1 extra turn on every quest",
        "extra_turns": 1,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.0,
    },
    {
        "id": "shadow_vestments",
        "name": "Shadow Vestments",
        "category": "armor",
        "cost": 500,
        "is_default": False,
        "visual": "Obsidian assassin shroud with violet trim",
        "effect": "Hint unlocks 1 turn earlier",
        "extra_turns": 0,
        "hint_reduction": 1,
        "gold_bonus_pct": 0.0,
    },
    {
        "id": "dragonbone_aegis",
        "name": "Dragonbone Aegis",
        "category": "armor",
        "cost": 800,
        "is_default": False,
        "visual": "Crimson dragon-scale armor and horned crest",
        "effect": "+1 extra turn & +15% Gold earned per quest",
        "extra_turns": 1,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.15,
    },
]

SWORDS: list[dict] = [
    {
        "id": "steel_broadsword",
        "name": "Steel Broadsword",
        "category": "sword",
        "cost": 0,
        "is_default": True,
        "visual": "Classic silver steel slash",
        "effect": "Standard baseline stats",
        "extra_turns": 0,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.0,
    },
    {
        "id": "elven_blade",
        "name": "Elven Blade",
        "category": "sword",
        "cost": 120,
        "is_default": False,
        "visual": "Emerald-silver rune edge",
        "effect": "+5% Gold earned per quest",
        "extra_turns": 0,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.05,
    },
    {
        "id": "sunfire_greatsword",
        "name": "Sunfire Greatsword",
        "category": "sword",
        "cost": 300,
        "is_default": False,
        "visual": "Blazing amber fire slash FX",
        "effect": "+10% Gold earned per quest",
        "extra_turns": 0,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.10,
    },
    {
        "id": "frostbite_claymore",
        "name": "Frostbite Claymore",
        "category": "sword",
        "cost": 450,
        "is_default": False,
        "visual": "Glacial ice crystal slash FX",
        "effect": "+15% Gold earned per quest",
        "extra_turns": 0,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.15,
    },
    {
        "id": "voidbreaker_blade",
        "name": "Voidbreaker Blade",
        "category": "sword",
        "cost": 750,
        "is_default": False,
        "visual": "Violet runic lightning slash FX",
        "effect": "+20% Gold earned per quest",
        "extra_turns": 0,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.20,
    },
]

PETS: list[dict] = [
    {
        "id": "none",
        "name": "None",
        "category": "pet",
        "cost": 0,
        "is_default": True,
        "visual": "Solo adventurer",
        "effect": "No companion passive",
        "extra_turns": 0,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.0,
    },
    {
        "id": "ember_fox",
        "name": "Ember Fox",
        "category": "pet",
        "cost": 200,
        "is_default": False,
        "visual": "Flame-tailed crimson fox sprite",
        "effect": "+10% Gold earned per quest",
        "extra_turns": 0,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.10,
    },
    {
        "id": "crystal_owl",
        "name": "Crystal Owl",
        "category": "pet",
        "cost": 350,
        "is_default": False,
        "visual": "Glowing azure arcane owl",
        "effect": "Hint unlocks 1 turn earlier",
        "extra_turns": 0,
        "hint_reduction": 1,
        "gold_bonus_pct": 0.0,
    },
    {
        "id": "baby_dragon",
        "name": "Baby Dragon",
        "category": "pet",
        "cost": 600,
        "is_default": False,
        "visual": "Winged emerald-gold wyrmling",
        "effect": "+15% Gold earned per quest",
        "extra_turns": 0,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.15,
    },
    {
        "id": "phoenix_chick",
        "name": "Phoenix Chick",
        "category": "pet",
        "cost": 900,
        "is_default": False,
        "visual": "Radiant solar-fire bird",
        "effect": "+1 extra turn on every quest",
        "extra_turns": 1,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.0,
    },
]

CONSUMABLES: list[dict] = [
    {
        "id": "elixir_reveal",
        "name": "Aegis Reveal Elixir",
        "category": "consumable",
        "cost": 60,
        "is_default": False,
        "visual": "Glowing azure potion phial",
        "effect": "Immediately reveals the hidden secret category (max 1 per quest)",
        "extra_turns": 0,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.0,
    },
    {
        "id": "hourglass_time",
        "name": "Hourglass of Time",
        "category": "consumable",
        "cost": 80,
        "is_default": False,
        "visual": "Gilded sandglass of arcane sands",
        "effect": "Grants +3 extra turns for the active battle (max 1 per quest)",
        "extra_turns": HOURGLASS_EXTRA_TURNS,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.0,
    },
    {
        "id": "oracle_scroll",
        "name": "Oracle's Scroll",
        "category": "consumable",
        "cost": 100,
        "is_default": False,
        "visual": "Runed parchment sealed in wax",
        "effect": "Grants an instant free AI hint without spending a turn (max 1 per quest)",
        "extra_turns": 0,
        "hint_reduction": 0,
        "gold_bonus_pct": 0.0,
    },
    {
        "id": "midas_charm",
        "name": "Midas Charm",
        "category": "consumable",
        "cost": 120,
        "is_default": False,
        "visual": "Stamped solar-gold medallion",
        "effect": "Grants +50% bonus Gold if the current quest ends in victory (max 1 per quest)",
        "extra_turns": 0,
        "hint_reduction": 0,
        "gold_bonus_pct": MIDAS_CHARM_BONUS_PCT,
    },
]

ALL_ITEMS: list[dict] = [*ARMORS, *SWORDS, *PETS, *CONSUMABLES]
ITEMS_BY_ID: dict[str, dict] = {item["id"]: item for item in ALL_ITEMS}
CONSUMABLES_BY_ID: dict[str, dict] = {item["id"]: item for item in CONSUMABLES}
GEAR_CATEGORIES = {"armor", "sword", "pet"}


def validate_biome(biome: str | None) -> str:
    """Validate and normalize realm biome key."""
    key = (biome or "dungeon").strip().lower()
    if key not in VALID_BIOMES:
        raise ValueError(f"Unknown realm '{key}'. Available realms: {', '.join(sorted(VALID_BIOMES))}.")
    return key


def get_biome_boss(biome: str | None, difficulty: str = "easy") -> dict[str, str]:
    """Return boss enemy key and display name for a given biome and difficulty tier."""
    biome_key = validate_biome(biome)
    diff_key = (difficulty or "easy").strip().lower()
    realm_bosses = BIOME_BOSSES[biome_key]
    return realm_bosses.get(diff_key, realm_bosses["easy"])


def compute_loadout_bonuses(
    armor_id: str | None, sword_id: str | None, pet_id: str | None
) -> dict:
    """Return additive quest modifiers from equipped armor, sword, and pet."""
    armor = ITEMS_BY_ID.get(armor_id or DEFAULT_EQUIPPED["armor"], ITEMS_BY_ID["iron_plate"])
    sword = ITEMS_BY_ID.get(sword_id or DEFAULT_EQUIPPED["sword"], ITEMS_BY_ID["steel_broadsword"])
    pet = ITEMS_BY_ID.get(pet_id or DEFAULT_EQUIPPED["pet"], ITEMS_BY_ID["none"])

    extra_turns = int(armor["extra_turns"]) + int(sword["extra_turns"]) + int(pet["extra_turns"])
    hint_reduction = (
        int(armor["hint_reduction"]) + int(sword["hint_reduction"]) + int(pet["hint_reduction"])
    )
    gold_bonus_pct = round(
        float(armor["gold_bonus_pct"]) + float(sword["gold_bonus_pct"]) + float(pet["gold_bonus_pct"]),
        4,
    )
    return {
        "extra_turns": extra_turns,
        "hint_reduction": hint_reduction,
        "gold_bonus_pct": gold_bonus_pct,
    }


def calculate_gold(
    status: str,
    difficulty: str = "easy",
    gold_bonus_pct: float = 0.0,
    midas_active: bool = False,
) -> int:
    """Calculate Gold awarded when a quest concludes."""
    if status == "lost":
        return LOSS_CONSOLATION_GOLD
    if status != "won":
        return 0
    base = BASE_WIN_GOLD.get((difficulty or "easy").strip().lower(), BASE_WIN_GOLD["easy"])
    multiplier = 1.0 + max(0.0, float(gold_bonus_pct)) + (MIDAS_CHARM_BONUS_PCT if midas_active else 0.0)
    return int(round(base * multiplier))
