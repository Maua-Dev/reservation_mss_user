import os
os.environ['STAGE'] = 'TEST'

import json
from unittest.mock import patch

import src.modules.refresh.app.refresh_presenter as presenter_module
from src.modules.refresh.app.refresh_presenter import lambda_handler
from src.shared.domain.entities.session import Session


def build_event(body: dict = None, cookie: str = None) -> dict:
    return {
        "version": "2.0",
        "routeKey": "$default",
        "rawPath": "/my/path",
        "headers": {"Cookie": cookie} if cookie else {"header1": "value1"},
        "requestContext": {
            "accountId": "123456789012",
            "apiId": "<urlid>",
            "requestId": "id",
            "routeKey": "$default",
            "stage": "$default"
        },
        "body": json.dumps(body if body is not None else {}),
        "pathParameters": None,
        "isBase64Encoded": None,
        "stageVariables": None
    }


class Test_RefreshPresenter:

    def test_refresh_presenter_missing_refresh_token(self):
        event = build_event(body={})

        response = lambda_handler(event, None)

        assert response["statusCode"] == 400
        assert json.loads(response["body"]) == "Field refresh_token is missing"

    def test_refresh_presenter_wrong_type_refresh_token(self):
        event = build_event(body={"refresh_token": 123})

        response = lambda_handler(event, None)

        assert response["statusCode"] == 400
        assert "refresh_token" in json.loads(response["body"])

    def test_refresh_presenter_invalid_jwt_shape(self):
        event = build_event(body={"refresh_token": "not-a-jwt"})

        response = lambda_handler(event, None)

        assert response["statusCode"] == 400

    def test_refresh_presenter_happy_path(self):
        user = presenter_module.user_repo.users_list[0]
        refresh_token = "aaa.bbb.ccc"
        presenter_module.session_repo.sessions = [
            Session(refresh_token=refresh_token, user_id=user.user_id)
        ]
        event = build_event(body={"refresh_token": refresh_token})

        with patch(
            "src.modules.refresh.app.refresh_usecase._verify_kms_jwt",
            return_value={"user_id": user.user_id, "typ": "refresh"},
        ), patch(
            "src.modules.refresh.app.refresh_usecase._sign_access_token",
            return_value="signed.access.token",
        ), patch(
            "src.modules.refresh.app.refresh_usecase._sign_refresh_token",
            return_value="signed.refresh.token",
        ):
            response = lambda_handler(event, None)

        body = json.loads(response["body"])

        assert response["statusCode"] == 200
        assert body["access_token"] == "signed.access.token"
        assert body["user"]["name"] == user.name
        assert body["user"]["role"] == user.role.value
        assert body["message"] == "Tokens refreshed successfully"
        assert "refresh_token" not in body
        assert response["headers"]["Set-Cookie"].startswith("refresh_token=signed.refresh.token")
        assert "HttpOnly" in response["headers"]["Set-Cookie"]
        assert presenter_module.session_repo.get_session(user.user_id).refresh_token == "signed.refresh.token"