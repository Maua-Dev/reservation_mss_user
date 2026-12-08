from src.shared.domain.entities.session import Session
from src.shared.infra.dto.session_dynamo_dto import SessionDynamoDTO


class TestSessionDynamoDto:

    def test_session_dto_from_entity(self):
        session = Session(
            refresh_token="refresh_token_1",
            user_id="00000000-0000-0000-0000-000000000001",
        )

        session_dto = SessionDynamoDTO.from_entity(session)

        assert session_dto == SessionDynamoDTO(
            refresh_token="refresh_token_1",
            user_id="00000000-0000-0000-0000-000000000001",
        )

    def test_session_dynamo_dto_to_dynamo(self):
        session_dto = SessionDynamoDTO(
            refresh_token="refresh_token_1",
            user_id="00000000-0000-0000-0000-000000000001",
        )

        assert session_dto.to_dynamo() == {
            "entity": "session",
            "refresh_token": "refresh_token_1",
            "user_id": "00000000-0000-0000-0000-000000000001",
        }

    def test_session_dynamo_dto_from_dynamo(self):
        session_dynamo = {
            "entity": "session",
            "refresh_token": "refresh_token_1",
            "user_id": "00000000-0000-0000-0000-000000000001",
        }

        session_dto = SessionDynamoDTO.from_dynamo(session_dynamo)

        assert session_dto == SessionDynamoDTO(
            refresh_token="refresh_token_1",
            user_id="00000000-0000-0000-0000-000000000001",
        )

    def test_session_dynamo_dto_to_entity(self):
        session_dto = SessionDynamoDTO(
            refresh_token="refresh_token_1",
            user_id="00000000-0000-0000-0000-000000000001",
        )

        session = session_dto.to_entity()

        assert session.refresh_token == "refresh_token_1"
        assert session.user_id == "00000000-0000-0000-0000-000000000001"
