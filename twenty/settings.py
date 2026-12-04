import json
import logging
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
load_dotenv(ROOT / ".env")

APP_DATA_DIR_NAME = "ChroniclesOfTindirin"
SENSITIVE_SETTING_KEYS = ("OPENAI_API_KEY", "SMTP_PASSWORD", "GMAIL_APP_PASSWORD", "PRIVACY_KEY")

logging.basicConfig(
    level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)


def get_data_dir() -> Path:
    """Return per-user writable data directory outside the install folder."""
    override = os.environ.get("TWENTY_DATA_DIR", "").strip()
    if override:
        data_dir = Path(override).expanduser()
    elif os.name == "nt":
        base = Path(os.environ.get("APPDATA", str(Path.home())))
        data_dir = base / APP_DATA_DIR_NAME
    else:
        data_dir = Path.home() / ".config" / "chronicles-of-tindirin"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def settings_file_path() -> Path:
    """Return path to the persistent player settings.json file."""
    return get_data_dir() / "settings.json"


def load_saved_settings() -> dict[str, str]:
    """Load player settings from settings.json if present and valid."""
    path = settings_file_path()
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(raw, dict):
        return {}
    return {
        str(k): str(v)
        for k, v in raw.items()
        if isinstance(k, str) and v is not None and str(v).strip() != ""
    }


def save_settings_file(updates: dict[str, str | None]) -> dict[str, str]:
    """Atomically merge updates into settings.json with owner-only permissions on POSIX."""
    current = load_saved_settings()
    for key, value in updates.items():
        if value is None or str(value).strip() == "":
            current.pop(key, None)
        else:
            current[key] = str(value).strip()

    path = settings_file_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(current, indent=2, sort_keys=True), encoding="utf-8")
    if os.name != "nt":
        try:
            os.chmod(tmp_path, 0o600)
        except OSError:
            pass
    os.replace(tmp_path, path)
    if os.name != "nt":
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    return current


def optional_setting(name: str, default: str = "") -> str:
    """Read setting with precedence: environment variable -> settings.json -> default."""
    env_val = os.environ.get(name)
    if env_val is not None and env_val.strip():
        return env_val.strip()
    saved_val = load_saved_settings().get(name, "").strip()
    if saved_val:
        return saved_val
    return default


def setting(name: str) -> str:
    """Read required setting from environment or settings.json."""
    value = optional_setting(name)
    if not value:
        raise RuntimeError(
            f"{name} is not set. Add it in Setup/Settings or {ROOT / '.env'}"
        )
    return value


def openai_settings() -> dict[str, str]:
    """Return active OpenAI API key and model name."""
    return {
        "api_key": setting("OPENAI_API_KEY"),
        "model": optional_setting("OPENAI_MODEL", "gpt-4o-mini"),
    }


def prices():
    """Return configured token pricing per million tokens if present."""
    try:
        return {
            "input": float(setting("OPENAI_PRICE_INPUT_PER_M")),
            "output": float(setting("OPENAI_PRICE_OUTPUT_PER_M")),
        }
    except (RuntimeError, ValueError):
        return None


def cors_origins() -> list[str]:
    """Return allowed CORS origins for local Nuxt dev servers."""
    raw = optional_setting("FRONTEND_ORIGIN", "http://localhost:3000,http://127.0.0.1:3000")
    origins = [item.strip() for item in raw.split(",") if item.strip()]
    return origins or ["http://localhost:3000", "http://127.0.0.1:3000"]


def mask_secret(value: str | None) -> str:
    """Mask a secret string, exposing at most the final four characters."""
    text = (value or "").strip()
    if not text:
        return ""
    if len(text) < 4:
        return "••••"
    return f"••••{text[-4:]}"


def infer_smtp_config(email_address: str) -> tuple[str, int]:
    """Infer SMTP host and port from a standard consumer email provider."""
    lowered = (email_address or "").strip().lower()
    if "@" not in lowered:
        return ("", 587)
    domain = lowered.split("@", 1)[1]
    if domain in {"gmail.com", "googlemail.com"}:
        return ("smtp.gmail.com", 465)
    if domain in {"outlook.com", "hotmail.com", "live.com", "msn.com"}:
        return ("smtp.office365.com", 587)
    if domain in {"yahoo.com", "ymail.com", "rocketmail.com"}:
        return ("smtp.mail.yahoo.com", 465)
    return ("", 587)


def get_setup_status(db_backend: str = "sqlite") -> dict:
    """Return non-secret setup readiness metadata safe to send to the local UI."""
    api_key = optional_setting("OPENAI_API_KEY")
    model = optional_setting("OPENAI_MODEL", "gpt-4o-mini")
    email_addr = optional_setting("SMTP_EMAIL") or optional_setting("GMAIL_ADDRESS")
    email_pw = optional_setting("SMTP_PASSWORD") or optional_setting("GMAIL_APP_PASSWORD")
    inferred_host, inferred_port = infer_smtp_config(email_addr)
    smtp_host = optional_setting("SMTP_HOST") or inferred_host
    port_raw = optional_setting("SMTP_PORT")
    try:
        smtp_port = int(port_raw) if port_raw else inferred_port
    except ValueError:
        smtp_port = inferred_port

    email_configured = bool(email_addr and email_pw and smtp_host)
    return {
        "configured": bool(api_key),
        "openai_key_configured": bool(api_key),
        "openai_key_masked": mask_secret(api_key),
        "openai_model": model,
        "email_configured": email_configured,
        "email_address": email_addr,
        "smtp_host": smtp_host,
        "smtp_port": smtp_port,
        "db_backend": db_backend,
    }


def clean_text(text: str) -> str:
    """Strip control chars and collapse whitespace."""
    return re.sub(r"\s+", " ", re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text)).strip()
