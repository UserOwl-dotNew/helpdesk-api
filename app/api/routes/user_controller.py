from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import IntegrityError

from app.core.database import DbSession
from app.core.security import CurrentUser
from app.models.models import User
from app.models.schemas import AccountDto, NewUserRequest, UserDto

router = APIRouter(prefix="/users")


@router.post("", status_code=201)
def create_user(request: NewUserRequest, session: DbSession) -> UserDto:
    try:
        with session.begin():
            user = User(email=request.email, display_name=request.display_name)
            session.add(user)
            session.flush()
            return UserDto.model_validate(user)
    except IntegrityError as error:
        if error.orig.diag.constraint_name == "uq_users_email":
            raise HTTPException(409, "A user with this email already exists") from error
        raise


@router.get("/me")
def get_me(user: CurrentUser) -> AccountDto:
    return AccountDto.model_validate(user)
