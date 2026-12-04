"""Merchant Shop and Hero Armory services backed by atomic DB transactions."""

from twenty import catalog, db, user_service


class ShopError(Exception):
    """Raised on invalid catalog requests, insufficient Gold, or ownership conflicts."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def _equipped_from_user_row(row: dict) -> dict[str, str]:
    return {
        "armor": row.get("equipped_armor") or catalog.DEFAULT_EQUIPPED["armor"],
        "sword": row.get("equipped_sword") or catalog.DEFAULT_EQUIPPED["sword"],
        "pet": row.get("equipped_pet") or catalog.DEFAULT_EQUIPPED["pet"],
    }


def _inventory_map(conn, user_id: str) -> dict[str, dict]:
    rows = conn.execute(
        "SELECT item_id, category, quantity, acquired_at FROM user_inventory WHERE user_id = %s",
        (user_id,),
    ).fetchall()
    return {row["item_id"]: row for row in rows}


def get_shop(user_id: str) -> dict:
    """Return full server-authoritative catalog annotated with ownership, stock, and affordability."""
    with db.connect() as conn:
        user_row = conn.execute(
            "SELECT * FROM users WHERE user_id = %s",
            (user_id,),
        ).fetchone()
        if not user_row:
            raise ShopError("Account not found.", status_code=404)
        inv = _inventory_map(conn, user_id)

    gold = int(user_row.get("gold", catalog.DEFAULT_STARTING_GOLD))
    equipped = _equipped_from_user_row(user_row)
    bonuses = catalog.compute_loadout_bonuses(
        equipped["armor"], equipped["sword"], equipped["pet"]
    )

    items = []
    for item in catalog.ALL_ITEMS:
        rec = inv.get(item["id"])
        qty = int(rec["quantity"]) if rec else (1 if item.get("is_default") else 0)
        owned = bool(item.get("is_default")) or (qty > 0)
        is_equipped = (
            item["category"] in catalog.GEAR_CATEGORIES
            and equipped.get(item["category"]) == item["id"]
        )
        items.append(
            {
                **item,
                "owned": owned,
                "quantity": qty,
                "equipped": is_equipped,
                "can_afford": gold >= int(item["cost"]),
            }
        )

    return {
        "gold": gold,
        "equipped": equipped,
        "bonuses": bonuses,
        "items": items,
    }


def buy_item(user_id: str, item_id: str, quantity: int = 1) -> dict:
    """Atomically purchase gear or consumables with user Gold."""
    clean_id = (item_id or "").strip()
    item = catalog.ITEMS_BY_ID.get(clean_id)
    if not item:
        raise ShopError(f"Unknown catalog item '{clean_id}'.", status_code=404)

    qty = int(quantity or 1)
    if item["category"] in catalog.GEAR_CATEGORIES:
        if qty != 1:
            raise ShopError("Equipment can only be purchased one at a time.", status_code=400)
        if item.get("is_default"):
            raise ShopError("You already own this starter equipment.", status_code=409)
    else:
        if not 1 <= qty <= 20:
            raise ShopError("Consumable quantity must be between 1 and 20.", status_code=400)

    total_cost = int(item["cost"]) * qty
    now_iso = db.utc_now_iso()

    with db.connect(immediate=True) as conn:
        user_row = conn.execute(
            "SELECT * FROM users WHERE user_id = %s FOR UPDATE",
            (user_id,),
        ).fetchone()
        if not user_row:
            raise ShopError("Account not found.", status_code=404)

        existing = conn.execute(
            "SELECT quantity FROM user_inventory WHERE user_id = %s AND item_id = %s",
            (user_id, clean_id),
        ).fetchone()

        if item["category"] in catalog.GEAR_CATEGORIES and existing is not None:
            raise ShopError(f"You already own {item['name']}.", status_code=409)

        current_gold = int(user_row.get("gold", catalog.DEFAULT_STARTING_GOLD))
        if current_gold < total_cost:
            raise ShopError(
                f"Not enough Gold ({current_gold} available, {total_cost} required).",
                status_code=409,
            )

        new_gold = current_gold - total_cost
        conn.execute(
            "UPDATE users SET gold = %s, updated_at = %s WHERE user_id = %s",
            (new_gold, now_iso, user_id),
        )
        inv_row = conn.execute(
            """
            INSERT INTO user_inventory (user_id, item_id, category, quantity, acquired_at)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (user_id, item_id)
            DO UPDATE SET quantity = user_inventory.quantity + EXCLUDED.quantity
            RETURNING quantity
            """,
            (user_id, clean_id, item["category"], qty, now_iso),
        ).fetchone()

    inventory_snapshot = get_inventory(user_id)
    return {
        "gold": new_gold,
        "item": item,
        "purchased_quantity": qty,
        "quantity": int(inv_row["quantity"]),
        "inventory": inventory_snapshot,
    }


def get_inventory(user_id: str) -> dict:
    """Return owned gear, consumable stack quantities, equipped slots, and active bonuses."""
    with db.connect() as conn:
        user_row = conn.execute(
            "SELECT * FROM users WHERE user_id = %s",
            (user_id,),
        ).fetchone()
        if not user_row:
            raise ShopError("Account not found.", status_code=404)
        inv = _inventory_map(conn, user_id)

    gold = int(user_row.get("gold", catalog.DEFAULT_STARTING_GOLD))
    equipped = _equipped_from_user_row(user_row)
    bonuses = catalog.compute_loadout_bonuses(
        equipped["armor"], equipped["sword"], equipped["pet"]
    )

    owned_gear: dict[str, list[dict]] = {"armor": [], "sword": [], "pet": []}
    for item in catalog.ALL_ITEMS:
        cat = item["category"]
        if cat in catalog.GEAR_CATEGORIES:
            if item.get("is_default") or item["id"] in inv:
                owned_gear[cat].append(
                    {**item, "owned": True, "equipped": equipped[cat] == item["id"]}
                )

    consumables = []
    for item in catalog.CONSUMABLES:
        rec = inv.get(item["id"])
        qty = int(rec["quantity"]) if rec else 0
        consumables.append({**item, "quantity": qty})

    return {
        "gold": gold,
        "equipped": equipped,
        "bonuses": bonuses,
        "owned_gear": owned_gear,
        "consumables": consumables,
    }


def equip_item(user_id: str, item_id: str) -> dict:
    """Equip an owned armor, sword, or pet onto the user profile."""
    clean_id = (item_id or "").strip()
    item = catalog.ITEMS_BY_ID.get(clean_id)
    if not item:
        raise ShopError(f"Unknown catalog item '{clean_id}'.", status_code=404)
    cat = item["category"]
    if cat not in catalog.GEAR_CATEGORIES:
        raise ShopError("Consumable items cannot be equipped; use them inside a quest.", status_code=400)

    slot_col = f"equipped_{cat}"
    with db.connect(immediate=True) as conn:
        user_row = conn.execute(
            "SELECT * FROM users WHERE user_id = %s FOR UPDATE",
            (user_id,),
        ).fetchone()
        if not user_row:
            raise ShopError("Account not found.", status_code=404)

        if not item.get("is_default"):
            owned = conn.execute(
                "SELECT 1 FROM user_inventory WHERE user_id = %s AND item_id = %s AND quantity > 0",
                (user_id, clean_id),
            ).fetchone()
            if owned is None:
                raise ShopError(f"You must buy {item['name']} before equipping it.", status_code=409)

        updated = conn.execute(
            f"UPDATE users SET {slot_col} = %s, updated_at = %s WHERE user_id = %s RETURNING *",
            (clean_id, db.utc_now_iso(), user_id),
        ).fetchone()

    safe = user_service.safe_user(user_service._row_to_user(updated))
    return {
        "equipped": {
            "armor": safe["equipped_armor"],
            "sword": safe["equipped_sword"],
            "pet": safe["equipped_pet"],
        },
        "bonuses": safe["bonuses"],
        "user": safe,
    }
