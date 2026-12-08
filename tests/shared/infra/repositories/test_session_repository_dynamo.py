import uuid

import pytest

from src.shared.domain.entities.session import Session
from src.shared.helpers.errors.usecase_errors import DuplicatedItem, NoItemsFound
from src.shared.infra.repositories.session_repository_dynamo import SessionRepositoryDynamo
from src.shared.infra.repositories.session_repository_mock import SessionRepositoryMock


class TestSessionRepositoryDynamo:

    @pytest.mark.skip("Can't run test in github actions")
    def test_dynamo_create_session(self):
        repo = SessionRepositoryDynamo()

        session = Session(
            refresh_token="novo_refresh_token",
            user_id="73bc6adb-c0d1-7054-26ab-e17454c477e9",
        )

        created = repo.create_session(session)

        assert created.refresh_token == session.refresh_token
        assert created.user_id == session.user_id

    @pytest.mark.skip("Can't run test in github actions")
    def test_dynamo_create_session_duplicated(self):
        repo = SessionRepositoryDynamo()
        mock_repo = SessionRepositoryMock()
        user_id = mock_repo.sessions[0].user_id

        with pytest.raises(DuplicatedItem):
            repo.create_session(
                Session(refresh_token="outro_token", user_id=user_id)
            )

    @pytest.mark.skip("Can't run test in github actions")
    def test_dynamo_get_session(self):
        repo = SessionRepositoryDynamo()
        mock_repo = SessionRepositoryMock()

        session_from_mock = mock_repo.sessions[0]
        session_from_dynamo = repo.get_session(session_from_mock.user_id)

        assert session_from_mock.__dict__ == session_from_dynamo.__dict__

    @pytest.mark.skip("Can't run test in github actions")
    def test_dynamo_get_session_not_found(self):
        repo = SessionRepositoryDynamo()

        with pytest.raises(NoItemsFound):
            repo.get_session(str(uuid.uuid4()))

    @pytest.mark.skip("Can't run test in github actions")
    def test_dynamo_update_session(self):
        repo = SessionRepositoryDynamo()
        user_id = "00000000-0000-0000-0000-000000000001"

        updated = repo.update_session(
            Session(refresh_token="token_atualizado", user_id=user_id)
        )

        assert updated.refresh_token == "token_atualizado"
        assert updated.user_id == user_id

    @pytest.mark.skip("Can't run test in github actions")
    def test_dynamo_update_session_not_found(self):
        repo = SessionRepositoryDynamo()

        with pytest.raises(NoItemsFound):
            repo.update_session(
                Session(refresh_token="token", user_id=str(uuid.uuid4()))
            )

    @pytest.mark.skip("Can't run test in github actions")
    def test_dynamo_delete_session(self):
        repo = SessionRepositoryDynamo()
        user_id = "73bc6adb-c0d1-7054-26ab-e17454c477e9"

        deleted = repo.delete_session(user_id)

        assert deleted.user_id == user_id

        with pytest.raises(NoItemsFound):
            repo.get_session(user_id)

    @pytest.mark.skip("Can't run test in github actions")
    def test_dynamo_delete_session_not_found(self):
        repo = SessionRepositoryDynamo()

        with pytest.raises(NoItemsFound):
            repo.delete_session(str(uuid.uuid4()))
