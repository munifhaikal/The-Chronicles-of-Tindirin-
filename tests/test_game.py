import pytest
from langgraph.checkpoint.memory import InMemorySaver

from twenty import graph, llm, rules
from twenty.game import Store


def test_graph_mermaid_contains_all_nodes():
    mermaid = graph.build_graph(InMemorySaver()).get_graph().draw_mermaid()
    for node in ("answer_question", "check_guess", "give_hint", "reveal"):
        assert node in mermaid


def test_guess_normalization_and_aliases():
    assert rules.is_correct("elephant", "an Elephant!") is True
    assert rules.is_correct("bicycle", "the bike") is True
    assert rules.is_correct("elephant", "elephant seal") is False


def test_question_increments_used_and_hides_secret(monkeypatch):
    monkeypatch.setattr(llm, "ask", lambda system, user: '{"answer": "yes", "closeness": 82}')
    store = Store()
    game_id = store.create("elephant")
    created = store.view(game_id)
    assert created["category"] == "animal"
    assert created["used"] == 0
    assert created["status"] == "playing"
    assert created["answer"] is None

    body = store.play(game_id, {"action": "ask", "text": "Does it have a trunk?"})
    assert body["used"] == 1
    assert body["status"] == "playing"
    assert body["answer"] is None
    assert body["history"][-1]["who"] == "host"
    assert body["history"][-1]["text"] == "yes"
    assert body["last_closeness"] == 82
    assert "elephant" not in str(body).lower()


def test_bad_reply_falls_back_to_unsure(monkeypatch):
    monkeypatch.setattr(llm, "ask", lambda system, user: "not valid json at all")
    store = Store()
    game_id = store.create("elephant")

    body = store.play(game_id, {"action": "ask", "text": "Is it grey?"})
    assert body["history"][-1]["who"] == "host"
    assert body["history"][-1]["text"] == "unsure"
    assert body["last_closeness"] == 25
    assert body["used"] == 1


def test_hint_gating_single_use_and_leak_guard(monkeypatch):
    def fake_ask(system: str, user: str) -> str:
        if "one sentence hint" in system:
            return '{"hint": "Think of an elephant with big ears."}'
        return '{"answer": "yes"}'

    monkeypatch.setattr(llm, "ask", fake_ask)
    store = Store()
    game_id = store.create("elephant")

    with pytest.raises(rules.BadMove):
        store.play(game_id, {"action": "hint"})

    view = None
    for i in range(rules.HINT_AFTER):
        view = store.play(game_id, {"action": "ask", "text": f"Question {i + 1}?"})

    assert view is not None and view["hint_ready"] is True

    hint_body = store.play(game_id, {"action": "hint"})
    assert hint_body["used"] == rules.HINT_AFTER + 1
    assert hint_body["hint_ready"] is False
    expected_fallback = rules.fallback_hint("elephant")
    assert hint_body["history"][-1] == {"who": "host", "text": f"Hint: {expected_fallback}"}
    assert "elephant" not in hint_body["history"][-1]["text"].lower()

    with pytest.raises(rules.BadMove):
        store.play(game_id, {"action": "hint"})


def test_wrong_guess_costs_turn_and_right_guess_wins():
    store = Store()
    game_id = store.create("bicycle")

    wrong = store.play(game_id, {"action": "guess", "text": "car"})
    assert wrong["used"] == 1
    assert wrong["status"] == "playing"
    assert wrong["answer"] is None

    right = store.play(game_id, {"action": "guess", "text": "the bike"})
    assert right["used"] == 2
    assert right["status"] == "won"
    assert right["answer"] == "bicycle"


def test_twenty_turns_triggers_reveal_and_blocks_further_moves(monkeypatch):
    monkeypatch.setattr(llm, "ask", lambda system, user: '{"answer": "no"}')
    store = Store()
    game_id = store.create("elephant")

    last_body = None
    for i in range(rules.MAX_QUESTIONS):
        last_body = store.play(
            game_id, {"action": "ask", "text": f"Turn {i + 1} question?"}
        )

    assert last_body is not None
    assert last_body["used"] == rules.MAX_QUESTIONS
    assert last_body["status"] == "lost"
    assert last_body["answer"] == "elephant"
    assert "elephant" in last_body["history"][-1]["text"].lower()

    with pytest.raises(rules.BadMove):
        store.play(game_id, {"action": "ask", "text": "One more question?"})


def test_input_length_validation_and_unknown_game():
    with pytest.raises(rules.BadMove):
        rules.clean_line("a")
    with pytest.raises(rules.BadMove):
        rules.clean_line("x" * 201)

    store = Store()
    with pytest.raises(KeyError):
        store.view("nonexistent-id")


def test_direct_guess_in_ask_wins_immediately(monkeypatch):
    assert rules.is_direct_guess("elephant", "elephant") is True
    assert rules.is_direct_guess("elephant", "is it an elephant?") is True
    assert rules.is_direct_guess("bicycle", "Could it be the bike?") is True
    assert rules.is_direct_guess("cat", "i guess cat") is True
    assert rules.is_direct_guess("laptop", "it's a laptop") is True

    assert rules.is_direct_guess("dog", "Is it smaller than a dog?") is False
    assert rules.is_direct_guess("bicycle", "Is it heavier than a bicycle?") is False
    assert rules.is_direct_guess("elephant", "Does it have a trunk?") is False

    def fail_if_called(system: str, user: str) -> str:
        raise AssertionError("LLM should not be called on a direct guess win!")

    monkeypatch.setattr(llm, "ask", fail_if_called)
    store = Store()
    game_id = store.create("elephant")
    won = store.play(game_id, {"action": "ask", "text": "Is it an elephant?"})
    assert won["status"] == "won"
    assert won["answer"] == "elephant"
    assert won["used"] == 1
    assert "elephant" in won["history"][-1]["text"].lower()


def test_difficulties_and_turn_limits(monkeypatch):
    from twenty.game import calculate_score

    easy = rules.get_difficulty("easy")
    med = rules.get_difficulty("medium")
    hard = rules.get_difficulty("hard")
    assert easy["enemy"] == "skeleton" and easy["max_questions"] == 20
    assert med["enemy"] == "shaman" and med["max_questions"] == 15
    assert hard["enemy"] == "guardian" and hard["max_questions"] == 12

    assert calculate_score("won", 2, False, "easy") == 280
    assert calculate_score("won", 2, False, "medium") == 345
    assert calculate_score("won", 2, False, "hard") == 400

    monkeypatch.setattr(llm, "ask", lambda system, user: '{"answer": "no"}')
    compiled = graph.build_graph(checkpointer=None)
    state = {
        "secret_id": "elephant",
        "history": [],
        "used": 11,
        "hinted": False,
        "status": "playing",
        "max_questions": 12,
        "turn": {"action": "ask", "text": "Is it tiny?"},
    }
    res = compiled.invoke(state)
    assert res["used"] == 12
    assert res["status"] == "lost"
