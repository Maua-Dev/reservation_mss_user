import base64
import json
import os
import re
import time

import boto3
import jwt
from jwt import PyJWKClient

from src.shared.helpers.errors.usecase_errors import EnvVarNotFound, InvalidJwtFormat

_JWT_B64 = re.compile(r"^[A-Za-z0-9_-]+$")

ACCESS_TOKEN_TTL_SECONDS = 30 * 60
REFRESH_TOKEN_TTL_SECONDS = 7 * 24 * 60 * 60

MICROSOFT_TENANT_ID = os.environ.get("MICROSOFT_TENANT_ID")
MICROSOFT_CLIENT_ID = os.environ.get("MICROSOFT_CLIENT_ID")

_MICROSOFT_JWKS_URI = (
    f"https://login.microsoftonline.com/{MICROSOFT_TENANT_ID}/discovery/v2.0/keys"
)

_MICROSOFT_ISSUERS = (
    f"https://login.microsoftonline.com/{MICROSOFT_TENANT_ID}/v2.0",
    f"https://sts.windows.net/{MICROSOFT_TENANT_ID}/",
)


def is_jwt_shape(token: str) -> bool:
    parts = token.split(".")
    if len(parts) != 3:
        return False

    for part in parts:
        if not part or _JWT_B64.fullmatch(part) is None:
            return False
        try:
            b64url_decode(part)
        except Exception:
            return False

    return True


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def kms_key_arn() -> str:
    key_arn = os.environ.get("LOGIN_KMS_SIGN_KEY_ARN")
    if not key_arn:
        raise EnvVarNotFound("LOGIN_KMS_SIGN_KEY_ARN")
    return key_arn


def sign_jwt(payload: dict) -> str:
    key_arn = kms_key_arn()
    header = {"alg": "RS256", "typ": "JWT"}
    header_bytes = json.dumps(header, separators=(",", ":")).encode()
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode()
    segments = b64url(header_bytes) + "." + b64url(payload_bytes)

    resp = boto3.client("kms").sign(
        KeyId=key_arn,
        Message=segments.encode("utf-8"),
        MessageType="RAW",
        SigningAlgorithm="RSASSA_PKCS1_V1_5_SHA_256",
    )
    return segments + "." + b64url(resp["Signature"])


def verify_kms_jwt(token: str, field_name: str = "token") -> dict:
    if not is_jwt_shape(token):
        raise InvalidJwtFormat(field_name)

    key_arn = kms_key_arn()
    header_b64, payload_b64, signature_b64 = token.split(".")
    segments = f"{header_b64}.{payload_b64}"

    try:
        boto3.client("kms").verify(
            KeyId=key_arn,
            Message=segments.encode("utf-8"),
            MessageType="RAW",
            Signature=b64url_decode(signature_b64),
            SigningAlgorithm="RSASSA_PKCS1_V1_5_SHA_256",
        )
        payload = json.loads(b64url_decode(payload_b64))
    except InvalidJwtFormat:
        raise
    except Exception as err:
        raise InvalidJwtFormat(field_name) from err

    if not isinstance(payload, dict):
        raise InvalidJwtFormat(field_name)

    exp = payload.get("exp")
    if exp is None or int(time.time()) >= int(exp):
        raise InvalidJwtFormat(field_name)

    return payload


def sign_access_token(user_id: str, role) -> str:
    role_value = role.value if hasattr(role, "value") else role
    return sign_jwt(
        {
            "user_id": str(user_id),
            "role": role_value,
            "exp": int(time.time()) + ACCESS_TOKEN_TTL_SECONDS,
        }
    )


def sign_refresh_token(user_id: str) -> str:
    return sign_jwt(
        {
            "user_id": str(user_id),
            "typ": "refresh",
            "exp": int(time.time()) + REFRESH_TOKEN_TTL_SECONDS,
        }
    )


def verify_microsoft_id_token(id_token: str) -> dict:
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


def extract_email(claims: dict) -> str | None:
    for key in ("preferred_username", "email", "upn"):
        value = claims.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None
