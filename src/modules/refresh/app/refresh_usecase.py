from typing import Tuple

from src.shared.domain.entities.session import Session
from src.shared.domain.entities.user import User
from src.shared.domain.repositories.session_repository_interface import ISessionRepository
from src.shared.domain.repositories.user_repository_interface import IUserRepository
from src.shared.helpers.errors.usecase_errors import ForbiddenAction, InvalidJwtFormat, NoItemsFound
from src.shared.helpers.functions.token_utils import (
    sign_access_token,
    sign_refresh_token,
    verify_kms_jwt,
)


class RefreshUsecase:
    def __init__(self, session_repo: ISessionRepository, user_repo: IUserRepository):
        self.session_repo = session_repo
        self.user_repo = user_repo

    def __call__(self, refresh_token: str) -> Tuple[str, str, User]:
        claims = verify_kms_jwt(refresh_token, field_name="refresh_token")

        if claims.get("typ") != "refresh":
            raise InvalidJwtFormat("refresh_token")

        user_id = claims.get("user_id")
        if not isinstance(user_id, str) or not user_id:
            raise InvalidJwtFormat("refresh_token")

        session = self.session_repo.get_session(user_id)

        if session.refresh_token != refresh_token:
            raise ForbiddenAction("refresh_token")

        user = self.user_repo.get_user(user_id)
        if user is None:
            raise NoItemsFound("user_id")

        access_token = sign_access_token(str(user.user_id), user.role)
        new_refresh_token = sign_refresh_token(str(user.user_id))

        self.session_repo.update_session(
            Session(refresh_token=new_refresh_token, user_id=str(user.user_id))
        )

        return access_token, new_refresh_token, user
