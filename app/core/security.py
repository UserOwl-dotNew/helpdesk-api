from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import SECRET_KEY
from app.core.database import DbSession
from app.models.models import Role, User

ACCESS_TOKEN_TTL = 900
ISSUER = "helpdesk-api"
AUDIENCE = "helpdesk-access"
ALGORITHM = "HS256"

password_hasher = PasswordHasher()
_dummy_hash = password_hasher.hash(token_urlsafe())
bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    # Do comparable work even when the account has no password.
    try:
        verified = password_hasher.verify(password_hash or _dummy_hash, password)
    except (InvalidHashError, VerificationError):
        return False
    return verified and password_hash is not None


def authentication_error(message: str = "Invalid or missing access token") -> HTTPException:
    return HTTPException(401, message, headers={"WWW-Authenticate": "Bearer"})


def get_signing_key() -> str:
    if SECRET_KEY is None or len(SECRET_KEY.strip().encode("utf-8")) < 32:
        raise HTTPException(503, "Authentication is not configured")
    return SECRET_KEY


def issue_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(seconds=ACCESS_TOKEN_TTL),
        "iss": ISSUER,
        "aud": AUDIENCE,
    }, get_signing_key(), algorithm=ALGORITHM)


def get_current_user(
    request: Request,
    session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise authentication_error()
    key = get_signing_key()
    try:
        payload = jwt.decode(
            credentials.credentials, key, algorithms=[ALGORITHM],
            issuer=ISSUER, audience=AUDIENCE,
            options={"require": ["sub", "iat", "exp", "iss", "aud"]},
        )
        user_id = int(payload["sub"])
        if not 0 < user_id <= 2**63 - 1:
            raise ValueError("Invalid user ID")
    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise authentication_error() from None

    with session.begin():
        user = session.get(User, user_id)
        if user is None or user.password_hash is None or not user.is_active:
            raise authentication_error()
        request.state.user_id = user.id
        return user


CurrentUser = Annotated[User, Depends(get_current_user)]



def require_ticket_actor(user: CurrentUser) -> User:
    if user.role not in {Role.USER, Role.ADMIN}:
        raise HTTPException(403, "Access denied")
    return user


TicketActor = Annotated[User, Depends(require_ticket_actor)]


