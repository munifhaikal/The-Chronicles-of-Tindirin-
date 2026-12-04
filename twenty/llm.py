import json
import re
import time
from functools import lru_cache

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ValidationError

from twenty.meter import meter
from twenty.settings import openai_settings


class BadReply(RuntimeError):
    pass


@lru_cache
def get_llm():
    options = openai_settings()
    return ChatOpenAI(model=options["model"], api_key=options["api_key"], temperature=1)


def reset_llm_cache() -> None:
    """Clear cached LLM client after settings are updated."""
    get_llm.cache_clear()


def test_openai_key(api_key: str, model: str = "gpt-4o-mini") -> dict:
    """Make one minimal request to verify an OpenAI API key works."""
    clean_key = (api_key or "").strip()
    clean_model = (model or "gpt-4o-mini").strip() or "gpt-4o-mini"
    if not clean_key:
        raise RuntimeError("Enter an OpenAI API key first.")
    try:
        client = ChatOpenAI(
            model=clean_model,
            api_key=clean_key,
            max_tokens=5,
            timeout=15,
        )
        client.invoke([HumanMessage("Reply with ok.")])
    except Exception as err:
        raise RuntimeError(
            f"OpenAI rejected the key or model ({type(err).__name__}): {err}"
        ) from None
    return {"ok": True, "model": clean_model}


def ask(system: str, user: str):
    started = time.perf_counter()
    response = get_llm().invoke([SystemMessage(system), HumanMessage(user)])
    elapsed = time.perf_counter() - started
    usage = getattr(response, "usage_metadata", None) or {}
    meter.record(
        elapsed,
        int(usage.get("input_tokens", 0) or 0),
        int(usage.get("output_tokens", 0) or 0),
    )
    return str(response.text).strip()


def ask_json(system: str, user: str, shape: type[BaseModel], tries: int = 2):
    rule = (
        "\nReply with only a JSON object with the fields: "
        + ", ".join(shape.model_fields)
        + "."
    )
    for _ in range(tries):
        found = re.search(r"\{.*\}", ask(system + rule, user), re.DOTALL)
        try:
            return shape.model_validate(json.loads(found.group(0)))
        except (AttributeError, json.JSONDecodeError, ValidationError):
            continue
    raise BadReply(f"No valid {shape.__name__} in the model's answers")
