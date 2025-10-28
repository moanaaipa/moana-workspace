
import base64
from typing import Annotated
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from fastapi.exceptions import HTTPException
import jwt
from jwt.exceptions import InvalidTokenError, ExpiredSignatureError
from core.config import config

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

key = base64.b64decode(config.CLERK_PEM_KEY).decode("utf-8")

async def clerk_authentication(token: Annotated[str, Depends(oauth2_scheme)]) -> str:
    """
    Validates the Clerk session token and returns the user ID if valid.
    """
    try:
        decoded_token = jwt.decode(token, key, algorithms=["RS256"])
        user_id = decoded_token["sub"]
        return user_id
    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except InvalidTokenError as e:
        raise HTTPException(status_code=401, detail="Invalid token")
