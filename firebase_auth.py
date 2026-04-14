import firebase_admin
from firebase_admin import credentials, auth
from fastapi import Header, HTTPException
from config import settings


def _build_cred() -> credentials.Certificate:
    # Handle all private key formats Windows might produce
    raw = settings.firebase_private_key
    # If the key was pasted with literal \n instead of real newlines
    if "\\n" in raw and "\n" not in raw:
        raw = raw.replace("\\n", "\n")
    # Strip surrounding quotes if present
    raw = raw.strip().strip('"').strip("'")
    return credentials.Certificate({
        "type": "service_account",
        "project_id": settings.firebase_project_id,
        "client_email": settings.firebase_client_email,
        "private_key": raw,
        "token_uri": "https://oauth2.googleapis.com/token",
    })


# Init Firebase Admin once
if not firebase_admin._apps:
    firebase_admin.initialize_app(_build_cred())


async def verify_token(authorization: str = Header(...)) -> dict:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = authorization.split("Bearer ")[1]

    try:
        decoded = auth.verify_id_token(token)
        return decoded
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
