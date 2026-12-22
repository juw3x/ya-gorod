import hashlib
import hmac
from typing import Optional

from fastapi import HTTPException, Request

from config import ADMIN_API_TOKEN, ADMIN_PASSWORD, ADMIN_SECRET, ADMIN_USERNAME

COOKIE_NAME = "yg_admin_session"


def _digest(value: str) -> str:
    return hmac.new(ADMIN_SECRET.encode("utf-8"), value.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_credentials(username: str, password: str) -> bool:
    if not ADMIN_PASSWORD:
        return False
    user_ok = hmac.compare_digest(username.encode("utf-8"), ADMIN_USERNAME.encode("utf-8"))
    pass_ok = hmac.compare_digest(password.encode("utf-8"), ADMIN_PASSWORD.encode("utf-8"))
    return user_ok and pass_ok


def sign_session(username: str) -> str:
    return f"{username}.{_digest(f'session:{username}')}"


def verify_session(token: Optional[str]) -> bool:
    if not token or "." not in token or not ADMIN_PASSWORD:
        return False
    value, sig = token.rsplit(".", 1)
    expected = _digest(f"session:{value}")
    sig_ok = hmac.compare_digest(sig.encode("utf-8"), expected.encode("utf-8"))
    user_ok = hmac.compare_digest(value.encode("utf-8"), ADMIN_USERNAME.encode("utf-8"))
    return sig_ok and user_ok


def is_admin_session(request: Request) -> bool:
    return verify_session(request.cookies.get(COOKIE_NAME))


def generate_csrf_token(request: Request) -> str:
    session_token = request.cookies.get(COOKIE_NAME) or ""
    if not session_token:
        return ""
    return _digest(f"csrf:{session_token}")


def verify_csrf(request: Request, token: Optional[str] = None) -> bool:
    expected = generate_csrf_token(request)
    provided = (token or request.headers.get("x-csrf-token") or "").strip()
    if not expected or not provided:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))


def require_csrf(request: Request, token: Optional[str] = None) -> None:
    if not verify_csrf(request, token):
        raise HTTPException(status_code=403, detail="Недействительный CSRF-токен")


def _extract_bearer_token(request: Request) -> str:
    header_token = request.headers.get("x-admin-token", "").strip()
    if header_token:
        return header_token
    auth_header = request.headers.get("authorization", "").strip()
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()
    return ""


def require_admin_api(request: Request) -> None:
    if is_admin_session(request):
        return
    token = _extract_bearer_token(request)
    if ADMIN_API_TOKEN and token:
        if hmac.compare_digest(token.encode("utf-8"), ADMIN_API_TOKEN.encode("utf-8")):
            return
    raise HTTPException(status_code=403, detail="Требуется авторизация администратора")
