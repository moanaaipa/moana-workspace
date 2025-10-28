from dataclasses import dataclass
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy import and_, select, update
from sqlalchemy.orm import joinedload
from database.session import get_db, AsyncSession
from models import User
from core.config import config
import stripe

from api.dependencies import clerk_authentication_with_user
from models.usage import Usage

stripe.api_key = config.STRIPE_SECRET_KEY

router = APIRouter()

@dataclass(frozen=True)
class PlanData:
    price_id: str
    clerk_user_id: str
    success_url: str
    cancel_url: str

@router.post("/api/stripe/create-checkout-session")
async def create_checkout_session(
    request: PlanData, 
    db: AsyncSession = Depends(get_db),
    ):
    user = await db.scalar(select(User).filter_by(clerk_user_id=request.clerk_user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Retrieve the price to check if it's a subscription and get product details
    price = await stripe.Price.retrieve_async(request.price_id)
    product = await stripe.Product.retrieve_async(price.product)
    
    line_items = [
        {
            "price": request.price_id,
            "quantity": 1,
        },
    ]
        
    session_params = {
        "success_url": request.success_url,
        "cancel_url": request.cancel_url,
        "payment_method_types": ["card"],
        "customer": user.stripe_user_id,
        "line_items": line_items
    }
    
    if price.recurring:
        session_params["mode"] = "subscription"
        
        agent_type = product.metadata.get("agent_type")
        
        match agent_type: 
            case "oleg":
                # 3 days for data analyst (oleg)
                trial_end = int((datetime.now() + timedelta(days=3)).timestamp())
                session_params["subscription_data"] = {
                    "trial_end": trial_end,
                    "trial_settings": {
                        "end_behavior": {
                            "missing_payment_method": "cancel"
                        }
                    }
                }
    else:
        session_params["mode"] = "payment"
    
    checkout_session = await stripe.checkout.Session.create_async(**session_params)
    
    return {
        "id": checkout_session.id,
        "url": checkout_session.url
    }
    
@router.get('/api/subscription/status/')
async def get_subscription_status(
    user: User = Depends(clerk_authentication_with_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Return subscription status with detailed usage and limits grouped by agent type.
    """

    # Fetch all usage records for the user
    usage_result = await db.execute(
        select(Usage)
            .where(and_(
                Usage.user_id == user.id,
                Usage.is_active == True
            ))
        )
    usages = usage_result.scalars().all()

    # Initialize response structure
    subscription_status = {
        "is_premium": user.is_premium,
        "agents": []  # List of agent-specific details
    }

    agent_data_map = {
        "q/a": {
            "limits": ["shallow_search_limit", "deep_search_limit"],
            "usage": ["shallow_search_used", "deep_search_used"]
        },
        "table": {
            "limits": ["file_upload_limit"],
            "usage": ["files_uploaded"]
        },
        "youtube": {
            "limits": ["youtube_video_limit"],
            "usage": ["videos_created"]
        },
        "lecture": {
            "limits": ["lecture_video_limit"],
            "usage": ["videos_created"]
        },
        "librarian": {
            "limits": ["input_files_pages_limit", "question_files_pages_limit"],
            "usage": ["input_files_pages_uploaded", "question_files_pages_uploaded"]
        },
        "hr": {
            "limits": ["chat_messages_limit"],
            "usage": ["chat_messages_sent"]
        },
        "oleg": {
            "limits": ["chat_messages_limit"],
            "usage": ["chat_messages_sent"]
        },
        "elvira": {
            "limits": ["chat_messages_limit"],
            "usage": ["chat_messages_sent"]
        },
        # "budget": {
        #     "limits": ["budgets_limit"],
        #     "usage": ["budgets_created"]
        # },
        "recruiter": {
            "limits": ["candidates_upload_limit"],
            "usage": ["candidates_uploaded"]
        },
        "calls": {
            "limits": ["media_upload_limit"],
            "usage": ["media_uploaded"]
        }
    }

    # Iterate through usages and group by agent type
    for usage in usages:
        agent_type = usage.details.get("agent_type", "unknown")
        if agent_type in agent_data_map:
            agent_data = {"agent_type": agent_type, "limits": {}, "usage": {}}
            for key in agent_data_map[agent_type]["limits"]:
                agent_data["limits"][key] = usage.details.get(key, 0)
            for key in agent_data_map[agent_type]["usage"]:
                agent_data["usage"][key] = usage.details.get(key, 0)
            subscription_status["agents"].append(agent_data)

    return subscription_status