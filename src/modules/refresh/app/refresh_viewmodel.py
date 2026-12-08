from src.shared.domain.entities.user import User


class RefreshViewmodel:
    def __init__(self, access_token: str, user: User):
        self.access_token = access_token
        self.user_name = user.name
        role = user.role
        self.user_role = role.value if hasattr(role, "value") else role
        self.message = "Tokens refreshed successfully"

    def to_dict(self) -> dict:
        return {
            "access_token": self.access_token,
            "user": {
                "name": self.user_name,
                "role": self.user_role,
            },
            "message": self.message,
        }
