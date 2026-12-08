from unittest.mock import patch

import pytest

from src.modules.login.app.login_usecase import LoginUsecase
from src.shared.domain.entities.session import Session
from src.shared.helpers.errors.usecase_errors import InvalidJwtFormat, NoItemsFound
from src.shared.infra.repositories.session_repository_mock import SessionRepositoryMock
from src.shared.infra.repositories.user_repository_mock import UserRepositoryMock


class TestLoginUsecase:
    def test_login_usecase_invalid_jwt_shape(self):
        usecase = LoginUsecase(
            user_repo=UserRepositoryMock(),
            session_repo=SessionRepositoryMock(),
        )

        with pytest.raises(InvalidJwtFormat):
            usecase(id_token="not-a-jwt")

    def test_login_usecase_user_not_found(self):
        usecase = LoginUsecase(
            user_repo=UserRepositoryMock(),
            session_repo=SessionRepositoryMock(),
        )

        with patch(
            "src.modules.login.app.login_usecase._verify_microsoft_id_token",
            return_value={
                "oid": "00000000-0000-0000-0000-000000000000",
                "preferred_username": "missing@maua.br",
            },
        ):
            with pytest.raises(NoItemsFound):
                usecase(id_token="aaa.bbb.ccc")

    def test_login_usecase_happy_path_by_oid(self):
        user_repo = UserRepositoryMock()
        session_repo = SessionRepositoryMock()
        user = user_repo.users_list[0]
        usecase = LoginUsecase(user_repo=user_repo, session_repo=session_repo)

        with patch(
            "src.modules.login.app.login_usecase._verify_microsoft_id_token",
            return_value={
                "oid": user.user_id,
                "preferred_username": user.email,
            },
        ), patch(
            "src.modules.login.app.login_usecase.sign_access_token",
            return_value="signed.access.token",
        ) as sign_access_mock, patch(
            "src.modules.login.app.login_usecase.sign_refresh_token",
            return_value="signed.refresh.token",
        ):
            access_token, refresh_token, returned_user = usecase(id_token="aaa.bbb.ccc")

        assert access_token == "signed.access.token"
        assert refresh_token == "signed.refresh.token"
        assert returned_user.user_id == user.user_id
        assert session_repo.get_session(user.user_id).refresh_token == "signed.refresh.token"

        sign_access_mock.assert_called_once_with(str(user.user_id), user.role)

    def test_login_usecase_fallback_lookup_by_email(self):
        user_repo = UserRepositoryMock()
        session_repo = SessionRepositoryMock()
        user = user_repo.users_list[0]
        usecase = LoginUsecase(user_repo=user_repo, session_repo=session_repo)

        with patch(
            "src.modules.login.app.login_usecase._verify_microsoft_id_token",
            return_value={
                "oid": "00000000-0000-0000-0000-000000000099",
                "email": user.email,
            },
        ), patch(
            "src.modules.login.app.login_usecase.sign_access_token",
            return_value="signed.access.token",
        ), patch(
            "src.modules.login.app.login_usecase.sign_refresh_token",
            return_value="signed.refresh.token",
        ):
            access_token, refresh_token, returned_user = usecase(id_token="aaa.bbb.ccc")

        assert access_token == "signed.access.token"
        assert refresh_token == "signed.refresh.token"
        assert returned_user.email == user.email
        assert session_repo.get_session(user.user_id).refresh_token == "signed.refresh.token"

    def test_login_usecase_updates_existing_session(self):
        user_repo = UserRepositoryMock()
        session_repo = SessionRepositoryMock()
        user = user_repo.users_list[0]
        session_repo.sessions = [
            Session(refresh_token="old.refresh.token", user_id=user.user_id)
        ]
        usecase = LoginUsecase(user_repo=user_repo, session_repo=session_repo)

        with patch(
            "src.modules.login.app.login_usecase._verify_microsoft_id_token",
            return_value={"oid": user.user_id, "preferred_username": user.email},
        ), patch(
            "src.modules.login.app.login_usecase.sign_access_token",
            return_value="signed.access.token",
        ), patch(
            "src.modules.login.app.login_usecase.sign_refresh_token",
            return_value="new.refresh.token",
        ):
            usecase(id_token="aaa.bbb.ccc")

        assert len(session_repo.sessions) == 1
        assert session_repo.get_session(user.user_id).refresh_token == "new.refresh.token"
