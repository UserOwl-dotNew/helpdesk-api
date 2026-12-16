from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.database import DbSession
from app.core.security import ACCESS_TOKEN_TTL, authentication_error, hash_password
from app.core.security import issue_access_token, verify_password
from app.models.models import User
from app.models.schemas import AccessTokenDto, AccountDto, LoginRequest, RegisterRequest

router = APIRouter(prefix="/auth")


@router.post("/register", status_code=201)
def register(request: RegisterRequest, session: DbSession) -> AccountDto:
    user = User(
        email=request.email,
        display_name=request.display_name or request.email.split("@", 1)[0][:100],
        password_hash=hash_password(request.password.get_secret_value()),
    )
    try:
        with session.begin():
            session.add(user)
            session.flush()
            return AccountDto.model_validate(user)
    except IntegrityError as error:
        if error.orig.diag.constraint_name == "uq_users_email":
            raise HTTPException(409, "A user with this email already exists") from error
        raise


@router.post("/login")
def login(request: LoginRequest, session: DbSession, response: Response, http_request: Request) -> AccessTokenDto:
    user = session.scalar(select(User).where(User.email == request.email))
    password_hash = user.password_hash if user is not None else None
    valid_password = verify_password(request.password.get_secret_value(), password_hash)
    if user is None or not valid_password:
        raise authentication_error("Invalid email or password")
    if not user.is_active:
        raise HTTPException(403, "User is inactive")
    response.headers["Cache-Control"] = "no-store"
    http_request.state.user_id = user.id
    return AccessTokenDto(
        access_token=issue_access_token(user.id),
        expires_in=ACCESS_TOKEN_TTL,
    )
