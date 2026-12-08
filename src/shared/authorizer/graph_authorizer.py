import base64
import json
import os
import re
import time

import boto3

from src.shared.environments import Environments

_JWT_B64 = re.compile(r"^[A-Za-z0-9_-]+$")


def _is_onboarding_route(method_arn: str) -> bool:
    """User may not exist in our DB yet (first login / self-registration)."""
    return "/auth-user" in method_arn or "/create-user" in method_arn


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def _is_jwt_shape(token: str) -> bool:
    parts = token.split(".")
    if len(parts) != 3:
        return False

    for part in parts:
        if not part or _JWT_B64.fullmatch(part) is None:
            return False
        try:
            _b64url_decode(part)
        except Exception:
            return False

    return True


def _verify_access_token(token: str) -> dict:
    if not _is_jwt_shape(token):
        raise Exception("Invalid JWT shape")

    key_arn = os.environ.get("LOGIN_KMS_SIGN_KEY_ARN")
    if not key_arn:
        raise Exception("LOGIN_KMS_SIGN_KEY_ARN environment variable not set")

    header_b64, payload_b64, signature_b64 = token.split(".")
    segments = f"{header_b64}.{payload_b64}"

    boto3.client("kms").verify(
        KeyId=key_arn,
        Message=segments.encode("utf-8"),
        MessageType="RAW",
        Signature=_b64url_decode(signature_b64),
        SigningAlgorithm="RSASSA_PKCS1_V1_5_SHA_256",
    )

    payload = json.loads(_b64url_decode(payload_b64))
    if not isinstance(payload, dict):
        raise Exception("Invalid JWT payload")

    if payload.get("typ") == "refresh":
        raise Exception("Refresh token is not allowed as access token")

    exp = payload.get("exp")
    if exp is None or int(time.time()) >= int(exp):
        raise Exception("Access token expired")

    user_id = payload.get("user_id")
    role = payload.get("role")
    if not isinstance(user_id, str) or not user_id.strip():
        raise Exception("Missing user_id in access token")
    if role is None or (isinstance(role, str) and not role.strip()):
        raise Exception("Missing role in access token")

    return payload


def lambda_handler(event, context):
    """
    Authorizer do API Gateway: valida o access JWT assinado pelo nosso KMS
    e injeta user_id + role no context (user_from_authorizer).
    """
    try:
        token = event["authorizationToken"].replace("Bearer ", "")
        method_arn = event["methodArn"]

        claims = _verify_access_token(token)
        user_id = str(claims["user_id"]).strip()
        role = claims["role"]
        if hasattr(role, "value"):
            role = role.value
        role = str(role)

        user_data = {
            "id": user_id,
            "user_id": user_id,
            "role": role,
        }

        if not _is_onboarding_route(method_arn):
            user_repo = Environments.get_user_repo_instance()
            user = user_repo.get_user(user_id=user_id)
            if user is None:
                raise Exception("User not found")

            user_data.update(
                {
                    "name": user.name,
                    "email": user.email,
                    "ra": user.ra,
                    "confirm_user": user.confirm_user,
                    "role": user.role.value if hasattr(user.role, "value") else user.role,
                }
            )

        policy = generate_policy(
            user_id,
            "Allow",
            method_arn,
            {"user": json.dumps(user_data)},
        )
        print(policy)
        return policy

    except Exception as e:
        print(f"Error: {e}")
        method_arn = event.get("methodArn")
        return generate_policy("user", "Deny", method_arn)


def generate_policy(principal_id, effect, method_arn, context=None):
    auth_response = {"principalId": principal_id}

    if effect:
        auth_response["policyDocument"] = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Action": "execute-api:Invoke",
                    "Effect": effect,
                    "Resource": method_arn,
                }
            ],
        }

    if context:
        auth_response["context"] = context

    print("PASSED AUTH RESPONSE")
    return auth_response
