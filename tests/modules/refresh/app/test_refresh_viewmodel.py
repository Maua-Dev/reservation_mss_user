from src.modules.refresh.app.refresh_viewmodel import RefreshViewmodel
from src.shared.infra.repositories.user_repository_mock import UserRepositoryMock


class TestRefreshViewmodel:
    def test_refresh_viewmodel(self):
        user = UserRepositoryMock().users_list[0]
        response = RefreshViewmodel(
            access_token="signed.access.token",
            user=user,
        ).to_dict()

        expected = {
            "access_token": "signed.access.token",
            "user": {
                "name": user.name,
                "role": user.role.value,
            },
            "message": "Tokens refreshed successfully",
        }

        assert response == expected
        assert "refresh_token" not in response
