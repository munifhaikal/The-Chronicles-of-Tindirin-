import re
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import APIRouter, Body, Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from twenty import db, llm, mailer, rules, settings, shop_service, user_service
from twenty.game import GameBusyError, PostgresStore

MAX_REQUEST_BODY_BYTES = 65_536
LOCAL_CLIENT_HOSTS = {"127.0.0.1", "::1", "localhost", "testclient"}
LOCAL_ORIGIN_RE = re.compile(r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        db.apply_schema()
    except Exception:
        pass
    yield


app = FastAPI(title="Chronicles of Tindirin API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins(),
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def limit_request_body_size(request: Request, call_next):
    body = await request.body()
    if len(body) > MAX_REQUEST_BODY_BYTES:
        return JSONResponse(
            status_code=413,
            content={"detail": f"Request body exceeds {MAX_REQUEST_BODY_BYTES} bytes limit."},
        )
    return await call_next(request)


pg_store = PostgresStore()


class RegisterRequest(BaseModel):
    in_game_id: str
    username: str
    email: str
    password: str
    confirm_password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class ForgotPasswordRequest(BaseModel):
    email: str


class VerifyResetRequest(BaseModel):
    reset_session_id: str
    code: str


class ResetPasswordRequest(BaseModel):
    reset_session_id: str
    new_password: str
    confirm_password: str


class CancelResetRequest(BaseModel):
    reset_session_id: str = ""


class UpdateUsernameRequest(BaseModel):
    username: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str
    confirm_password: str


class TextMove(BaseModel):
    text: str


class CreateGameRequest(BaseModel):
    difficulty: Literal["easy", "medium", "hard"] = "easy"
    biome: str = "dungeon"


class BuyItemRequest(BaseModel):
    item_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class EquipItemRequest(BaseModel):
    item_id: str


class UseItemRequest(BaseModel):
    item_id: str


class TestOpenAIRequest(BaseModel):
    api_key: str
    model: str = "gpt-4o-mini"


class TestEmailRequest(BaseModel):
    email_address: str
    app_password: str
    smtp_host: str = ""
    smtp_port: int | None = None


class SaveSetupRequest(BaseModel):
    openai_api_key: str | None = None
    openai_model: str | None = None
    email_address: str | None = None
    email_app_password: str | None = None
    smtp_host: str | None = None
    smtp_port: int | None = None
    skip_email: bool = False


def _extract_bearer(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        token = parts[1].strip()
        return token or None
    return None


def require_user(
    authorization: Annotated[str | None, Header()] = None,
) -> tuple[str, dict]:
    token = _extract_bearer(authorization)
    try:
        user = user_service.validate_session(token)
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err))
    if not token or not user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return token, user


def require_local_request(request: Request) -> None:
    client_host = request.client.host if request.client else ""
    if client_host not in LOCAL_CLIENT_HOSTS:
        raise HTTPException(
            status_code=403,
            detail="Setup endpoints are restricted to local requests.",
        )
    origin = request.headers.get("origin", "").strip()
    if origin and not LOCAL_ORIGIN_RE.fullmatch(origin):
        raise HTTPException(
            status_code=403,
            detail="Setup endpoints do not accept external origins.",
        )


CurrentUserDep = Annotated[tuple[str, dict], Depends(require_user)]


def _run_auth(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except user_service.AuthError as err:
        raise HTTPException(status_code=err.status_code, detail=str(err))
    except db.ImmutableFieldError as err:
        raise HTTPException(status_code=400, detail=str(err))
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err))


def _run_shop(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except shop_service.ShopError as err:
        raise HTTPException(status_code=err.status_code, detail=str(err))
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err))


def _play_or_error(user_id: str, game_id: str, turn: dict) -> dict:
    try:
        return pg_store.play(user_id, game_id, turn)
    except KeyError:
        raise HTTPException(status_code=404, detail="Game not found.")
    except GameBusyError as err:
        raise HTTPException(status_code=409, detail=str(err))
    except rules.BadMove as err:
        raise HTTPException(status_code=409, detail=str(err))
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err))


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "db_backend": db.backend_name()}


auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post("/register", status_code=201)
def register(body: RegisterRequest) -> dict:
    user = _run_auth(
        user_service.register_user,
        body.in_game_id,
        body.username,
        body.email,
        body.password,
        body.confirm_password,
    )
    return {"user": user}


@auth_router.post("/login")
def login(body: LoginRequest) -> dict:
    token, user = _run_auth(user_service.login_user, body.email, body.password)
    return {"token": token, "user": user}


@auth_router.post("/logout")
def logout(auth: CurrentUserDep) -> dict:
    token, _ = auth
    _run_auth(user_service.revoke_session, token)
    return {"message": "Signed out."}


@auth_router.post("/forgot-password")
def forgot_password(body: ForgotPasswordRequest) -> dict:
    return _run_auth(user_service.request_password_reset, body.email)


@auth_router.post("/verify-reset-code")
def verify_reset_code(body: VerifyResetRequest) -> dict:
    return _run_auth(
        user_service.verify_reset_code, body.reset_session_id, body.code
    )


@auth_router.post("/reset-password")
def reset_password(body: ResetPasswordRequest) -> dict:
    _run_auth(
        user_service.complete_password_reset,
        body.reset_session_id,
        body.new_password,
        body.confirm_password,
    )
    return {"message": "Password updated. You can now sign in with your new password."}


@auth_router.post("/cancel-reset")
def cancel_reset(body: CancelResetRequest) -> dict:
    _run_auth(user_service.cancel_password_reset, body.reset_session_id)
    return {"cancelled": True}


me_router = APIRouter(prefix="/me", tags=["profile"])


@me_router.get("")
def get_me(auth: CurrentUserDep) -> dict:
    _, user = auth
    stats = _run_auth(user_service.get_user_stats, user["user_id"])
    return {"user": user, "stats": stats}


@me_router.patch("/username")
def update_my_username(body: UpdateUsernameRequest, auth: CurrentUserDep) -> dict:
    _, user = auth
    updated = _run_auth(user_service.update_username, user["user_id"], body.username)
    return {"user": updated}


@me_router.post("/change-password")
def change_my_password(body: ChangePasswordRequest, auth: CurrentUserDep) -> dict:
    token, user = auth
    _run_auth(
        user_service.change_password,
        user["user_id"],
        body.current_password,
        body.new_password,
        body.confirm_password,
        token,
    )
    return {"message": "Password changed successfully."}


games_router = APIRouter(prefix="/games", tags=["games"])


@games_router.post("")
def create_game(
    auth: CurrentUserDep,
    body: Annotated[CreateGameRequest | None, Body()] = None,
) -> dict:
    _, user = auth
    difficulty = body.difficulty if body else "easy"
    biome = body.biome if body else "dungeon"
    try:
        return pg_store.create(user["user_id"], difficulty=difficulty, biome=biome)
    except rules.BadMove as err:
        raise HTTPException(status_code=400, detail=str(err))
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err))


@games_router.patch("/{game_id}/difficulty")
def change_game_difficulty(
    game_id: str,
    body: CreateGameRequest,
    auth: CurrentUserDep,
) -> dict:
    _, user = auth
    try:
        return pg_store.set_difficulty(
            user["user_id"], game_id, body.difficulty, biome=body.biome
        )
    except KeyError:
        raise HTTPException(status_code=404, detail="Game not found.")
    except GameBusyError as err:
        raise HTTPException(status_code=409, detail=str(err))
    except rules.BadMove as err:
        raise HTTPException(status_code=409, detail=str(err))
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err))


@games_router.get("")
def list_games(auth: CurrentUserDep) -> dict:
    _, user = auth
    try:
        return {"games": pg_store.list_games(user["user_id"])}
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err))


@games_router.get("/latest")
def latest_game(auth: CurrentUserDep) -> dict | None:
    _, user = auth
    try:
        return pg_store.latest_game(user["user_id"])
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err))


@games_router.get("/{game_id}")
def get_game(game_id: str, auth: CurrentUserDep) -> dict:
    _, user = auth
    try:
        return pg_store.get_game(user["user_id"], game_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Game not found.")
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err))


@games_router.post("/{game_id}/ask")
def ask_question(game_id: str, body: TextMove, auth: CurrentUserDep) -> dict:
    _, user = auth
    try:
        text = rules.clean_line(body.text)
    except rules.BadMove as err:
        raise HTTPException(status_code=409, detail=str(err))
    return _play_or_error(user["user_id"], game_id, {"action": "ask", "text": text})


@games_router.post("/{game_id}/guess")
def make_guess(game_id: str, body: TextMove, auth: CurrentUserDep) -> dict:
    _, user = auth
    try:
        text = rules.clean_line(body.text)
    except rules.BadMove as err:
        raise HTTPException(status_code=409, detail=str(err))
    return _play_or_error(user["user_id"], game_id, {"action": "guess", "text": text})


@games_router.post("/{game_id}/hint")
def use_hint(game_id: str, auth: CurrentUserDep) -> dict:
    _, user = auth
    return _play_or_error(user["user_id"], game_id, {"action": "hint"})


@games_router.post("/{game_id}/use-item")
def use_battle_item(
    game_id: str,
    body: UseItemRequest,
    auth: CurrentUserDep,
) -> dict:
    _, user = auth
    try:
        return pg_store.use_item(user["user_id"], game_id, body.item_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Game not found.")
    except GameBusyError as err:
        raise HTTPException(status_code=409, detail=str(err))
    except rules.BadMove as err:
        raise HTTPException(status_code=409, detail=str(err))
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err))


shop_router = APIRouter(prefix="/shop", tags=["shop"])


@shop_router.get("")
def get_shop_catalog(auth: CurrentUserDep) -> dict:
    _, user = auth
    return _run_shop(shop_service.get_shop, user["user_id"])


@shop_router.post("/buy")
def buy_shop_item(body: BuyItemRequest, auth: CurrentUserDep) -> dict:
    _, user = auth
    return _run_shop(shop_service.buy_item, user["user_id"], body.item_id, body.quantity)


inventory_router = APIRouter(prefix="/inventory", tags=["inventory"])


@inventory_router.get("")
def get_my_inventory(auth: CurrentUserDep) -> dict:
    _, user = auth
    return _run_shop(shop_service.get_inventory, user["user_id"])


@inventory_router.post("/equip")
def equip_gear(body: EquipItemRequest, auth: CurrentUserDep) -> dict:
    _, user = auth
    return _run_shop(shop_service.equip_item, user["user_id"], body.item_id)


setup_router = APIRouter(
    prefix="/setup",
    tags=["setup"],
    dependencies=[Depends(require_local_request)],
)


@setup_router.get("/status")
def setup_status() -> dict:
    return settings.get_setup_status(db_backend=db.backend_name())


@setup_router.post("/test-openai")
def setup_test_openai(body: TestOpenAIRequest) -> dict:
    try:
        return llm.test_openai_key(body.api_key, body.model)
    except RuntimeError as err:
        raise HTTPException(status_code=400, detail=str(err))


@setup_router.post("/test-email")
def setup_test_email(body: TestEmailRequest) -> dict:
    try:
        note = mailer.send_test_email(
            body.email_address,
            body.app_password,
            smtp_host=body.smtp_host,
            smtp_port=body.smtp_port,
        )
        return {"ok": True, "message": note}
    except mailer.MailError as err:
        raise HTTPException(status_code=400, detail=str(err))


@setup_router.post("/save")
def setup_save(body: SaveSetupRequest) -> dict:
    current = settings.get_setup_status(db_backend=db.backend_name())
    new_key = (body.openai_api_key or "").strip()
    if not new_key and not current["openai_key_configured"]:
        raise HTTPException(
            status_code=400,
            detail="An OpenAI API key is required before saving.",
        )

    updates: dict[str, str | None] = {}
    if new_key:
        updates["OPENAI_API_KEY"] = new_key
    if body.openai_model is not None and body.openai_model.strip():
        updates["OPENAI_MODEL"] = body.openai_model.strip()

    if body.skip_email:
        updates["SMTP_EMAIL"] = None
        updates["SMTP_PASSWORD"] = None
        updates["SMTP_HOST"] = None
        updates["SMTP_PORT"] = None
        updates["GMAIL_ADDRESS"] = None
        updates["GMAIL_APP_PASSWORD"] = None
    else:
        email_addr = (body.email_address or "").strip()
        if email_addr:
            try:
                mailer.check_address(email_addr)
            except mailer.MailError as err:
                raise HTTPException(status_code=400, detail=str(err))
            inferred_host, inferred_port = settings.infer_smtp_config(email_addr)
            updates["SMTP_EMAIL"] = email_addr
            if body.email_app_password is not None and body.email_app_password.strip():
                updates["SMTP_PASSWORD"] = body.email_app_password.replace(" ", "").strip()
            host = (body.smtp_host or "").strip() or inferred_host
            if host:
                updates["SMTP_HOST"] = host
            port = body.smtp_port or inferred_port
            if port:
                updates["SMTP_PORT"] = str(port)

    settings.save_settings_file(updates)
    llm.reset_llm_cache()
    return settings.get_setup_status(db_backend=db.backend_name())


@app.get("/leaderboard")
def get_leaderboard(auth: CurrentUserDep) -> dict:
    _, user = auth
    try:
        entries = pg_store.leaderboard()
    except RuntimeError as err:
        raise HTTPException(status_code=503, detail=str(err))
    my_rank = next(
        (entry["rank"] for entry in entries if entry["in_game_id"] == user["in_game_id"]),
        None,
    )
    return {
        "entries": entries,
        "my_rank": my_rank,
        "my_in_game_id": user["in_game_id"],
    }


app.include_router(auth_router)
app.include_router(me_router)
app.include_router(games_router)
app.include_router(shop_router)
app.include_router(inventory_router)
app.include_router(setup_router)

FRONTEND_DIST = (settings.ROOT / "frontend" / ".output" / "public").resolve()
_RESERVED_API_PREFIXES = (
    "auth/",
    "auth",
    "me/",
    "me",
    "games/",
    "games",
    "shop/",
    "shop",
    "inventory/",
    "inventory",
    "setup/",
    "setup",
    "leaderboard",
    "health",
    "docs",
    "redoc",
    "openapi.json",
)


@app.get("/{full_path:path}", include_in_schema=False)
def serve_static_frontend(full_path: str):
    if not (FRONTEND_DIST / "index.html").is_file():
        raise HTTPException(status_code=404, detail="Not Found")
    clean = (full_path or "").lstrip("/")
    if clean in _RESERVED_API_PREFIXES or clean.startswith(
        tuple(p for p in _RESERVED_API_PREFIXES if p.endswith("/"))
    ):
        raise HTTPException(status_code=404, detail="Not Found")

    if clean:
        target = (FRONTEND_DIST / clean).resolve()
        if not target.is_relative_to(FRONTEND_DIST):
            raise HTTPException(status_code=403, detail="Forbidden")
        if target.is_file():
            return FileResponse(target)
        html_target = (FRONTEND_DIST / clean / "index.html").resolve()
        if html_target.is_relative_to(FRONTEND_DIST) and html_target.is_file():
            return FileResponse(html_target)

    return FileResponse(FRONTEND_DIST / "index.html")
