from src.shared.domain.entities.session import Session
from src.shared.domain.repositories.session_repository_interface import ISessionRepository
from src.shared.environments import Environments
from src.shared.helpers.errors.usecase_errors import DuplicatedItem, NoItemsFound
from src.shared.infra.dto.session_dynamo_dto import SessionDynamoDTO
from src.shared.infra.external.dynamo.datasources.dynamo_datasource import DynamoDatasource


class SessionRepositoryDynamo(ISessionRepository):

    @staticmethod
    def partition_key_format() -> str:
        return "session"

    @staticmethod
    def sort_key_format(user_id: str) -> str:
        return f"{user_id}"

    def __init__(self):
        self.dynamo = DynamoDatasource(
            endpoint_url=Environments.get_envs().endpoint_url,
            dynamo_table_name=Environments.get_envs().dynamo_table_name,
            region=Environments.get_envs().region,
            partition_key=Environments.get_envs().dynamo_partition_key,
            sort_key=Environments.get_envs().dynamo_sort_key,
        )

    def create_session(self, session: Session) -> Session:
        existing = self.dynamo.get_item(
            partition_key=self.partition_key_format(),
            sort_key=self.sort_key_format(user_id=session.user_id),
        )
        if "Item" in existing:
            raise DuplicatedItem("user_id")

        session_dto = SessionDynamoDTO.from_entity(session=session)
        self.dynamo.put_item(
            partition_key=self.partition_key_format(),
            sort_key=self.sort_key_format(user_id=session.user_id),
            item=session_dto.to_dynamo(),
            is_decimal=True,
        )
        return session

    def get_session(self, user_id: str) -> Session:
        session_data = self.dynamo.get_item(
            partition_key=self.partition_key_format(),
            sort_key=self.sort_key_format(user_id=user_id),
        )

        if "Item" not in session_data:
            raise NoItemsFound("user_id")

        return SessionDynamoDTO.from_dynamo(session_data.get("Item")).to_entity()

    def update_session(self, session: Session) -> Session:
        existing = self.dynamo.get_item(
            partition_key=self.partition_key_format(),
            sort_key=self.sort_key_format(user_id=session.user_id),
        )
        if "Item" not in existing:
            raise NoItemsFound("user_id")

        response = self.dynamo.update_item(
            partition_key=self.partition_key_format(),
            sort_key=self.sort_key_format(user_id=session.user_id),
            update_dict={"refresh_token": session.refresh_token},
        )

        if "Attributes" not in response:
            raise NoItemsFound("user_id")

        return SessionDynamoDTO.from_dynamo(response["Attributes"]).to_entity()

    def delete_session(self, user_id: str) -> Session:
        deleted = self.dynamo.delete_item(
            partition_key=self.partition_key_format(),
            sort_key=self.sort_key_format(user_id=user_id),
        )

        if "Attributes" not in deleted:
            raise NoItemsFound("user_id")

        return SessionDynamoDTO.from_dynamo(deleted["Attributes"]).to_entity()
