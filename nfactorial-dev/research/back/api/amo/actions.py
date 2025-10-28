import hashlib
import hmac
import logging
from typing import Optional
import uuid

from fastapi import APIRouter, HTTPException, Query, Body, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from core.config import config
import requests

from database.session import get_db
from models.integration import Integration, AmoIntegrationStatus, IntegrationName

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post('/api/amo/debug')
async def debug_amo_request(request: Request):
    """Debug endpoint to print request body and headers"""
    try:
        # Get request headers
        headers = dict(request.headers)
        
        # Get request body
        body = await request.json()
        
        print("AMO Debug Request:")
        print(f"Headers: {headers}")
        print(f"Body: {body}")
        
        return {
            "headers": headers,
            "body": body
        }
        
    except Exception as e:
        logger.error(f"Error in debug endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post('/api/amo/secrets')
async def amo_secrets(
    client_id: str = Body(...),
    client_secret: str = Body(...),
    state: str = Body(...),
    db: AsyncSession = Depends(get_db)
):
    """Endpoint to save AMO integration secrets"""
    try:
        # Create new integration record with just the secrets
        integration = Integration(
            name=IntegrationName.AMO,
            status=AmoIntegrationStatus.PENDING,
            creds={
                "client_id": client_id,
                "client_secret": client_secret
            },
            agent_id=state
        )
        db.add(integration)
        await db.commit()

        return {"status": "success", "integration_id": integration.id}

    except Exception as e:
        logger.error(f"Error saving AMO secrets: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post('/api/amo/activate')
async def activate_amo_integration(
    code: str = Body(...),
    state: str = Body(...),
    db: AsyncSession = Depends(get_db)
):
    """Endpoint to activate AMO integration using authorization code"""
    try:
        # Prepare request to get access token
        token_url = "https://www.amocrm.ru/oauth2/access_token"
        # Get integration with credentials from db
        integration = await db.scalar(
            select(Integration)
            .where(Integration.agent_id == state)
            .where(Integration.name == IntegrationName.AMO)
            .where(Integration.status == AmoIntegrationStatus.PENDING)
        )
        
        if not integration:
            raise HTTPException(status_code=404, detail="Integration not found")

        payload = {
            "client_id": integration.creds["client_id"],
            "client_secret": integration.creds["client_secret"], 
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": "https://research.nfactorial.dev/amo/callback"
        }

        response = requests.post(token_url, json=payload)
        if response.status_code != 200:
            error_details = response.text
            logger.error(f"AMO token request failed: {error_details}")
            raise HTTPException(status_code=response.status_code, detail="Failed to obtain access token")
        
        token_data = response.json()
        
        # Update existing integration with token data
        integration.status = AmoIntegrationStatus.PROCESSING
        integration.creds = {**integration.creds, **token_data}  # Merge existing creds with token data
        await db.commit()

        return {"status": "success", "integration_id": integration.id}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error activating AMO integration: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

# @router.get('/api/amo/deactivate')
# async def deactivate_amo_agent(
#     client_uuid: str = Query(...),
#     signature: str = Query(...), 
#     account_id: int = Query(...)
# ):
#     """Webhook handler for when AMO app is deactivated"""
#     try:
#         # Verify client ID matches
#         if client_uuid != config.AMO_CLIENT_ID:
#             raise HTTPException(status_code=400, detail="Invalid hook signature")

#         # Generate signature for verification
#         message = f"{config.AMO_CLIENT_ID}|{account_id}"
#         expected_signature = hmac.new(
#             config.AMO_CLIENT_SECRET.encode(),
#             message.encode(),
#             hashlib.sha256
#         ).hexdigest()

#         # Verify signature matches
#         if not hmac.compare_digest(signature, expected_signature):
#             raise HTTPException(status_code=400, detail="Invalid hook signature")

#         # TODO: AMO Add logic to deactivate AMO integration for this account
#         logger.info(f"AMO integration deactivated for account {account_id}")
        
#         return {"status": "success"}

#     except HTTPException:
#         raise
#     except Exception as e:
#         logger.error(f"Error processing AMO deactivation webhook: {str(e)}")
#         raise HTTPException(status_code=500, detail="Internal server error")
