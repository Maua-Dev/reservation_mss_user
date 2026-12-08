import os
from typing import Tuple

import jwt
from jwt import PyJWKClient

from src.shared.domain.entities.session import Session
from src.shared.domain.entities.user import User
from src.shared.domain.repositories.session_repository_interface import ISessionRepository
from src.shared.domain.repositories.user_repository_interface import IUserRepository
from src.shared.helpers.errors.usecase_errors import InvalidJwtFormat, NoItemsFound
from src.shared.helpers.functions.token_utils import (
    is_jwt_shape,
    sign_access_token,
    sign_refresh_token,
)

MICROSOFT_TENANT_ID = os.environ.get("MICROSOFT_TENANT_ID")
MICROSOFT_CLIENT_ID = os.environ.get("MICROSOFT_CLIENT_ID")

_MICROSOFT_JWKS_URI = (
    f"https://login.microsoftonline.com/{MICROSOFT_TENANT_ID}/discovery/v2.0/keys"
)

_MICROSOFT_ISSUERS = (
    f"https://login.microsoftonline.com/{MICROSOFT_TENANT_ID}/v2.0",
    f"https://sts.windows.net/{MICROSOFT_TENANT_ID}/",
)


def _verify_microsoft_id_token(id_token: str) -> dict:
    jwks_client = PyJWKClient(_MICROSOFT_JWKS_URI)
    signing_key = jwks_client.get_signing_key_from_jwt(id_token)
    return jwt.decode(
        id_token,
        signing_key.key,
        algorithms=["RS256"],
        audience=MICROSOFT_CLIENT_ID,
        issuer=_MICROSOFT_ISSUERS,
        options={"require": ["exp", "iss", "aud"]},
    )


def _extract_email(claims: dict) -> str | None:
    for key in ("preferred_username", "email", "upn"):
        value = claims.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


class LoginUsecase:
    def __init__(self, user_repo: IUserRepository, session_repo: ISessionRepository):
        self.user_repo = user_repo
        self.session_repo = session_repo

    def __call__(self, id_token: str) -> Tuple[str, str, User]:
        if not is_jwt_shape(id_token):
            raise InvalidJwtFormat("id_token")

        try:
            claims = _verify_microsoft_id_token(id_token)
        except Exception as err:
            raise InvalidJwtFormat("id_token") from err

        microsoft_oid = claims.get("oid") or claims.get("sub")
        email = _extract_email(claims)

        user = None

        if isinstance(microsoft_oid, str) and microsoft_oid.strip():
            user = self.user_repo.get_user(user_id=microsoft_oid.strip())

        if user is None and email is not None:
            email_lower = email.lower()
            for candidate in self.user_repo.get_all_users():
                if candidate.email and candidate.email.lower() == email_lower:
                    user = candidate
                    break

        if user is None:
            raise NoItemsFound("user")

        access_token = sign_access_token(str(user.user_id), user.role)
        refresh_token = sign_refresh_token(str(user.user_id))

        session = Session(refresh_token=refresh_token, user_id=str(user.user_id))
        try:
            self.session_repo.get_session(user.user_id)
            self.session_repo.update_session(session)
        except NoItemsFound:
            self.session_repo.create_session(session)

        return access_token, refresh_token, user
