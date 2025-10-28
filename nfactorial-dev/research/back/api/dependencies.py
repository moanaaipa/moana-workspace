
import base64
from functools import wraps
from typing import Annotated, Callable
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from fastapi.exceptions import HTTPException
import jwt
from jwt.exceptions import InvalidTokenError, ExpiredSignatureError
from sqlalchemy import Tuple, select
from core.config import config
from database.session import AsyncSession, get_db
from models.user import User
from services.usage_service import UsageService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

key = base64.b64decode(config.CLERK_PEM_KEY).decode("utf-8")

async def clerk_authentication_with_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: AsyncSession = Depends(get_db)
) -> User:
    try:
        decoded_token = jwt.decode(token, key, algorithms=["RS256"])
        clerk_user_id = decoded_token["sub"]
        
        user_result = await db.execute(
            select(User).where(User.clerk_user_id == clerk_user_id)
        )
        user = user_result.scalars().first()
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")            
            
        return user
        
    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except InvalidTokenError as e:
        raise HTTPException(status_code=401, detail="Invalid token")
    
def protected_route():
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, user: User = Depends(clerk_authentication_with_user), **kwargs):
            return await func(*args, user=user, **kwargs)
        return wrapper
    return decorator

async def get_usage_service(db: AsyncSession = Depends(get_db)) -> UsageService:
    return UsageService(db)