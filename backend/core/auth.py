import jwt
from fastapi import Header, HTTPException

from core.config import settings

JWKS_URL = "https://hvtemofoyvxccmnptimj.supabase.co/auth/v1/.well-known/jwks.json"


def get_current_user(authorization: str = Header(default="")):
    authorization_parts = authorization.split(" ")

    if not authorization.startswith("Bearer ") or len(authorization_parts) != 2:
        raise HTTPException(status_code=401, detail="missing or invalid Authorization header")

    token = authorization_parts[1]

    jwks_client = jwt.PyJWKClient(JWKS_URL)
    signing_key = jwks_client.get_signing_key_from_jwt(token)

    try:
        payload = jwt.decode(token, signing_key, algorithms=["ES256"], audience="authenticated")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="invalid or expired token")

    return payload


def require_status_api_key(x_api_key: str = Header(default="")):
    # Static-token gate: /status is the only publicly routed endpoint.
    if x_api_key != settings.status_api_key:
        raise HTTPException(status_code=403, detail="invalid API key")
