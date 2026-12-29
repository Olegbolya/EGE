"""OAuth code flow. Browser cookies hold no profile data or provider tokens."""
import base64
import hashlib
import secrets
from datetime import timedelta
from urllib.parse import urlencode, urlsplit

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.helpers import _serialize_user, _touch_streak
from app.models import LoginFlow, User, utcnow
from app.routers.auth import create_user
from app.schemas import RegisterIn
from app.security import check_rate_limit, create_access_token

router = APIRouter(prefix="/api/auth/id")
COOKIE = "__Host-bezshpor-flow"
AUTH = {"vk": "https://id.vk.com/authorize", "yandex": "https://oauth.yandex.ru/authorize"}


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def configured():
    if settings.BETA_MODE:
        return {}
    origin = settings.PUBLIC_BASE_URL.rstrip("/")
    parts = urlsplit(origin)
    if (parts.scheme != "https" or not parts.hostname or parts.username is not None
            or parts.path or parts.query or parts.fragment):
        return {}
    return {k: v for k, v in (("vk", settings.VK_CLIENT_ID),
                              ("yandex", settings.YANDEX_CLIENT_ID if settings.YANDEX_CLIENT_SECRET else "")) if v}


@router.get("/options")
def options():
    return {"providers": list(configured()), "version": settings.LEGAL_DOCS_VERSION,
            "demo": not settings.BETA_MODE and settings.PUBLICATION_MODE == "development" and settings.ENABLE_DEMO_LOGIN,
            "beta": settings.BETA_MODE, "synthetic_only": settings.BETA_LOCAL_TEST,
            "registration_open": settings.BETA_MODE and (settings.BETA_LOCAL_TEST or settings.BETA_RELEASE_READY)}


def callback(provider):
    return settings.PUBLIC_BASE_URL.rstrip("/") + "/api/auth/id/" + provider + "/callback"


def bind(response, value):
    response.set_cookie(COOKIE, value, max_age=600, secure=True, httponly=True, samesite="lax", path="/")
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"


@router.get("/{provider}/start")
def start(provider: str, request: Request, db: Session = Depends(get_db)):
    client = configured().get(provider)
    if not client:
        raise HTTPException(503, "Способ входа пока не настроен.")
    check_rate_limit(f"id_start:{request.client.host if request.client else 0}", 120, 60)
    browser, state, verifier = (secrets.token_urlsafe(48) for _ in range(3))
    db.execute(delete(LoginFlow).where(LoginFlow.expires <= utcnow()))
    db.add(LoginFlow(browser=digest(browser), provider=provider, state_hash=digest(state),
                     verifier=verifier, expires=utcnow() + timedelta(minutes=10)))
    db.commit()
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    params = dict(client_id=client, response_type="code", redirect_uri=callback(provider),
                  state=state, code_challenge=challenge, code_challenge_method="S256")
    if provider == "yandex":
        params["scope"] = "login:info"
    response = RedirectResponse(AUTH[provider] + "?" + urlencode(params), 303)
    bind(response, browser)
    return response


def exchange(provider, client, code, verifier, state, device):
    data = dict(grant_type="authorization_code", client_id=client, code=code,
                code_verifier=verifier, redirect_uri=callback(provider))
    with httpx.Client(timeout=8) as http:
        if provider == "vk":
            if not device:
                raise ValueError()
            data.update(device_id=device, state=state)
            token = http.post("https://id.vk.com/oauth2/auth", data=data).raise_for_status().json()
            if token.get("error") or not token.get("access_token") or token.get("state") != state:
                raise ValueError()
            sub = token["user_id"]
        else:
            data.update(client_secret=settings.YANDEX_CLIENT_SECRET)
            token = http.post("https://oauth.yandex.ru/token", data=data).raise_for_status().json()
            info = http.get("https://login.yandex.ru/info", params={"format": "json"},
                            headers={"Authorization": "OAuth " + token["access_token"]}).raise_for_status().json()
            if str(info["client_id"]) != client:
                raise ValueError()
            sub = info["id"]
    if not isinstance(sub, (str, int)) or not str(sub).isdigit() or int(sub) <= 0:
        raise ValueError()
    return digest(f"{provider}:{client}:{sub}")


@router.get("/{provider}/callback")
def receive(provider: str, request: Request, code: str = "", state: str = "", device_id: str = "",
            db: Session = Depends(get_db)):
    fail = RedirectResponse("/app/?id=error", 303, headers={"Referrer-Policy": "no-referrer", "Cache-Control": "no-store"})
    client = configured().get(provider)
    row = db.get(LoginFlow, digest(request.cookies.get(COOKIE, "")))
    if (not client or not code or not row or row.identity or row.provider != provider or row.expires <= utcnow()
            or not secrets.compare_digest(row.state_hash, digest(state))):
        return fail
    verifier = row.verifier
    if db.execute(delete(LoginFlow).where(LoginFlow.browser == row.browser)).rowcount != 1:
        return fail
    db.commit()
    try:
        subject = exchange(provider, client, code, verifier, state, device_id)
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        return fail
    ticket = secrets.token_urlsafe(48)
    db.add(LoginFlow(browser=digest(ticket), provider=provider, identity=subject, state_hash="", verifier="",
                     expires=utcnow() + timedelta(minutes=10)))
    db.commit()
    response = RedirectResponse("/app/?id=ready", 303)
    bind(response, ticket)
    return response


@router.post("/finish")
def finish(request: Request, response: Response, payload: dict | None = None, db: Session = Depends(get_db)):
    if request.headers.get("origin") != settings.PUBLIC_BASE_URL.rstrip("/"):
        raise HTTPException(403, "Вход доступен только на сайте сервиса.")
    row = db.get(LoginFlow, digest(request.cookies.get(COOKIE, "")))
    if not row or not row.identity or row.expires <= utcnow() or row.provider not in configured():
        raise HTTPException(401, "Время входа истекло. Войдите заново.")
    # Unique, non-routable internal key in the legacy NOT NULL column.
    key = f"id:{row.provider}:{row.identity}"
    user = db.scalar(select(User).where(User.email == key))
    response.headers["Cache-Control"] = "no-store"
    if user is None and payload is None:
        return {"registration": True, "provider": row.provider}
    if db.execute(delete(LoginFlow).where(LoginFlow.browser == row.browser)).rowcount != 1:
        raise HTTPException(409, "Запрос уже обработан.")
    response.delete_cookie(COOKIE, path="/", secure=True, httponly=True)
    if user:
        from app.beta import account_allowed
        if not account_allowed(user):
            raise HTTPException(401, "Доступ отозван.")
        if user.password_hash != "!social":
            raise HTTPException(409, "Автоматическое объединение запрещено.")
        _touch_streak(user)
        db.commit()
        return {"token": create_access_token(user.id, user.role, user.session_version), "user": _serialize_user(user)}
    from pydantic import ValidationError
    try:
        form = RegisterIn.model_validate({**payload, "email": key, "password": secrets.token_hex(24),
                                          "consent_parent": False, "consent_marketing": False})
    except ValidationError:
        raise HTTPException(422, "Проверьте данные профиля.")
    if form.age_category == "under_14":
        raise HTTPException(403, "Самостоятельная регистрация доступна с 14 лет.")
    if form.offer_version != settings.LEGAL_DOCS_VERSION:
        raise HTTPException(409, "Условия изменились. Обновите страницу.")
    return create_user(form, db, social=True)
