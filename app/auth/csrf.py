import secrets

from fastapi import HTTPException, Request, status


def generate_csrf_token(request: Request) -> str:
    token = secrets.token_urlsafe(32)
    request.session["csrf_token"] = token

    return token


def validate_csrf_token(request: Request, token: str | None):
    session_token = request.session.get("csrf_token")

    if (
        not session_token
        or not token
        or not secrets.compare_digest(session_token, token)
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid CSRF token"
        )
