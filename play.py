from twenty import rules
from twenty.game import Store


def parse_move(raw: str) -> dict | None:
    text = raw.strip()
    lowered = text.lower()
    if lowered in {"quit", "exit"}:
        return None
    if lowered == "hint":
        return {"action": "hint"}
    if lowered.startswith("guess"):
        guess_text = rules.clean_line(text[5:])
        return {"action": "guess", "text": guess_text}
    question = rules.clean_line(text)
    return {"action": "ask", "text": question}


def play_round(store: Store) -> bool:
    game_id = store.create()
    view = store.view(game_id)
    seen = len(view["history"])
    hint_notified = False

    print(f"\nNew game started! Category: {view['category']}")
    print(f"Turns: {view['used']}/{view['max']}")

    while view["status"] == "playing":
        try:
            raw = input("\n> ")
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            return False

        try:
            turn = parse_move(raw)
        except rules.BadMove as err:
            print(err)
            continue

        if turn is None:
            print("Thanks for playing!")
            return False

        try:
            view = store.play(game_id, turn)
        except rules.BadMove as err:
            print(err)
            continue

        for entry in view["history"][seen:]:
            label = "You" if entry["who"] == "you" else "Host"
            print(f"{label}: {entry['text']}")
        seen = len(view["history"])

        if view["status"] == "playing":
            remaining = view["max"] - view["used"]
            print(f"Turns: {view['used']}/{view['max']} ({remaining} left)")
            if view["hint_ready"] and not hint_notified:
                print("Hint unlocked! Type 'hint' to use it.")
                hint_notified = True

    if view["status"] == "won":
        print(f"\nYou won in {view['used']} turn(s)! The secret was '{view['answer']}'.")
    else:
        print(f"\nGame over! You ran out of turns. The secret was '{view['answer']}'.")

    try:
        again = input("\nPlay again? (y/n) ").strip().lower()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
        return False
    return again in {"y", "yes"}


def main() -> None:
    print("=== Twenty Questions ===")
    print("Commands:")
    print("  - Type any yes/no question (2-200 chars)")
    print("  - Type 'guess <answer>' to guess the secret")
    print(f"  - Type 'hint' after {rules.HINT_AFTER} turns for a clue")
    print("  - Type 'quit' to exit")

    store = Store()
    while play_round(store):
        pass


if __name__ == "__main__":
    main()
