from src.shared.domain.entities.session import Session


class SessionDynamoDTO:
    refresh_token: str
    user_id: str

    def __init__(self, refresh_token: str, user_id: str):
        self.refresh_token = refresh_token
        self.user_id = user_id

    @staticmethod
    def from_entity(session: Session) -> "SessionDynamoDTO":
        return SessionDynamoDTO(
            refresh_token=session.refresh_token,
            user_id=session.user_id,
        )

    def to_dynamo(self) -> dict:
        return {
            "entity": "session",
            "refresh_token": self.refresh_token,
            "user_id": self.user_id,
        }

    @staticmethod
    def from_dynamo(session_data: dict) -> "SessionDynamoDTO":
        return SessionDynamoDTO(
            refresh_token=str(session_data["refresh_token"]),
            user_id=str(session_data["user_id"]),
        )

    def to_entity(self) -> Session:
        return Session(
            refresh_token=self.refresh_token,
            user_id=self.user_id,
        )

    def __repr__(self):
        return f"SessionDynamoDTO(refresh_token={self.refresh_token}, user_id={self.user_id})"

    def __eq__(self, other):
        return self.__dict__ == other.__dict__
