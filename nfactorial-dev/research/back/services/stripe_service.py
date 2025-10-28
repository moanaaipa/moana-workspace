from datetime import datetime, timezone
import uuid
from fastapi import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import String, and_, cast, func, select, update
import stripe

from models import User
from core.posthog_log import posthog_log as posthog
from models.usage import Usage

class StripeService:
    relevant_events = {
        "checkout.session.completed",
        "customer.created",
        "customer.updated",
        "invoice.payment_succeeded",
    }
    
    def __init__(self, db: AsyncSession):
        self.db = db

    async def handle_event(self, event: dict):
        """ Routes Stripe events to specific handler methods. """
        event_type = event["type"]
        event_data = event["data"]["object"]
        
        if(event_type not in self.relevant_events):
            return
        print(f"Handling event: {event_type}")

        handler = getattr(self, f"handle_{event_type.replace('.', '_')}", None)
        if handler:
            await handler(event_data)
        else:
            print(f"No handler for event type: {event_type}")

    async def handle_customer_created(self, event_data: dict):
        """ Handle new customer creation. """
        customer_id = event_data['id']
        email = event_data['email']
        await self.db.execute(update(User).where(User.email == email).values(stripe_user_id=customer_id))
        await self.db.commit()
        
        posthog.capture("stripe_service", "Customer Created", {
            "customer_id": customer_id,
            "email": email
        })
        
    async def handle_customer_updated(self, event_data: dict):
        """ Handle customer updates. """
        customer_id = event_data['id']
        email = event_data['email']
        await self.db.execute(update(User).where(User.email == email).values(stripe_user_id=customer_id))
        await self.db.commit()
        
        posthog.capture("stripe_service", "Customer Updated", {
            "customer_id": customer_id,
            "email": email
        })

    async def _handle_qa_agent(self, user_id: str, product_id: str, metadata: dict) -> dict:
        """Handle Q/A agent type specific metadata"""
        return {
            "agent_type": "q/a",
            "shallow_search_limit": int(metadata.get("shallow_search_limit", 0)),
            "deep_search_limit": int(metadata.get("deep_search_limit", 0)),
            "shallow_search_used": 0,
            "deep_search_used": 0,
            "model": metadata.get("model", "llama")
        }
        
    async def _handle_table_agent(self, user_id: str, product_id: str, metadata: dict) -> dict:
        """Handle table agent type specific metadata"""
        return {
            "agent_type": "table",
            "files_upload_limit": int(metadata.get("files_upload_limit", 0)),
            "files_uploaded": 0
        }
        
    async def _handle_youtube_agent(self, user_id: str, product_id: str, metadata: dict) -> dict:
        """Handle youtube agent type specific metadata"""
        return {
            "agent_type": "youtube",
            "youtube_video_limit": int(metadata.get("video_limit", 0)),
            "videos_created": 0
        }
        
    async def _handle_lecture_agent(self, user_id: str, product_id: str, metadata: dict) -> dict:
        """Handle lecture agent type specific metadata"""
        print(metadata)
        return {
            "agent_type": "lecture",
            "lecture_video_limit": int(metadata.get("video_limit", 0)),
            "videos_created": 0
        }
        
    async def _handle_librarian_agent(self, user_id: str, product_id: str, metadata: dict) -> dict:
        """Handle lecture agent type specific metadata"""
        print(metadata)
        return {
            "agent_type": "librarian",
            "input_files_pages_limit": int(metadata.get("input_files_pages_limit", 0)),
            "question_files_pages_limit": int(metadata.get("question_files_pages_limit", 0)),
            "input_files_pages_uploaded": 0,
            "question_files_pages_uploaded": 0
        }
    
    async def _handle_hr_agent(self, user_id: str, product_id: str, metadata: dict) -> dict:
        """Handle HR agent type specific metadata"""
        return {
            "agent_type": "hr",
            "chat_messages_limit": int(metadata.get("chat_messages_limit", 0)),
            "chat_messages_sent": 0
        }
    
    async def _handle_oleg_agent(self, user_id: str, product_id: str, metadata: dict, subscription_data: dict = None) -> dict:
        """Handle Oleg agent type specific metadata"""
        base_details = {
            "agent_type": "oleg",
            "chat_messages_limit": int(metadata.get("chat_messages_limit", 0)),
            "chat_messages_sent": 0
        }
        
        # Add trial information if available
        if subscription_data and subscription_data.get("trial_end"):
            trial_end = datetime.fromtimestamp(subscription_data["trial_end"], timezone.utc)
            
            base_details.update({
                "trial_end": trial_end.isoformat(),  # Convert to ISO format string
                "is_trial": True,
                "trial_status": "active"  # Can be: active, ended, converted
            })
            
        print('base_details for oleg', base_details)
            
        return base_details
    
    async def _handle_elvira_agent(self, user_id: str, product_id: str, metadata: dict) -> dict:
        """Handle Elvira agent type specific metadata"""
        return {
            "agent_type": "elvira",
            "chat_messages_limit": int(metadata.get("chat_messages_limit", 0)),
            "chat_messages_sent": 0
        }

    async def _handle_budget_agent(self, user_id: str, product_id: str, metadata: dict) -> dict:
        return {
            "agent_type": "budget",
            "budgets_limit": int(metadata.get("budgets_limit", 0)),
            "budgets_created": 0
        }
        
    async def _handle_recruiter_agent(self, user_id: str, product_id: str, metadata: dict) -> dict:
        """Handle recruiter agent type specific metadata"""
        return {
            "agent_type": "recruiter",
            "candidates_upload_limit": int(metadata.get("candidates_upload_limit", 1000)),
            "candidates_uploaded": 0
        }

    async def _handle_calls_agent(self, user_id: str, product_id: str, metadata: dict) -> dict:
        """Handle calls agent type specific metadata"""
        return {
            "agent_type": "calls", 
            "media_upload_limit": int(metadata.get("media_upload_limit", 15)),
            "media_uploaded": 0
        }

    async def _process_one_time_purchase(self, user_id: str, product_id: str, product_metadata: dict):
        """Process one-time purchase for any agent type"""
        try:
            agent_type = product_metadata.get("agent_type")
            if not agent_type:
                print(f"No agent_type found in product metadata for product {product_id}")
                return

            details = None
            match agent_type:
                case "q/a":
                    details = await self._handle_qa_agent(
                        user_id, product_id, product_metadata
                    )
                case "table":
                    details = await self._handle_table_agent(
                        user_id, product_id, product_metadata
                    )
                case "youtube":
                    details = await self._handle_youtube_agent(
                        user_id, product_id, product_metadata
                    )
                case "lecture":
                    details = await self._handle_lecture_agent(
                        user_id, product_id, product_metadata
                    )
                case "librarian":
                    details = await self._handle_librarian_agent(
                        user_id, product_id, product_metadata
                    )
                case "hr":
                    details = await self._handle_hr_agent(
                        user_id, product_id, product_metadata
                    )
                case "oleg":
                    details = await self._handle_oleg_agent(
                        user_id, product_id, product_metadata
                    )
                case "elvira":
                    details = await self._handle_elvira_agent(
                        user_id, product_id, product_metadata
                    )
                case "budget":
                    details = await self._handle_budget_agent(
                        user_id, product_id, product_metadata
                    )
                case "recruiter":
                    details = await self._handle_recruiter_agent(
                        user_id, product_id, product_metadata
                    )
                case "calls":
                    details = await self._handle_calls_agent(
                        user_id, product_id, product_metadata
                    )
                case _:
                    print(f"Unhandled agent type: {agent_type}")
                    return

            # Create new usage record without deactivating existing ones
            usage = Usage(
                user_id=user_id,
                stripe_product_id=product_id,
                is_active=True,
                details=details,
            )
            self.db.add(usage)
            
            posthog.capture("stripe_service", f"{agent_type.capitalize()} One-Time Purchase", {
                "user_id": user_id,
                "product_id": product_id,
                "details": details
            })

        except Exception as e:
            print(f"Error processing one-time purchase: {str(e)}")
            raise

    async def _process_subscription(self, user_id: str, product_id: str, product_metadata: dict, subscription_data: dict = None):
        """Process subscription for any agent type"""
        try:
            agent_type = product_metadata.get("agent_type")
            if not agent_type:
                print(f"No agent_type found in product metadata for product {product_id}")
                return

            # Deactivate existing active subscriptions for this agent type
            await self.db.execute(
                update(Usage)
                .where(
                    and_(
                        Usage.user_id == user_id,
                        Usage.is_active == True,
                        func.json_extract_path_text(Usage.details, 'agent_type') == agent_type
                    )
                )
                .values(is_active=False)
                .execution_options(synchronize_session="fetch")
            )

            details = None
            match agent_type:
                case "q/a":
                    details = await self._handle_qa_agent(
                        user_id, product_id, product_metadata
                    )
                case "table":
                    details = await self._handle_table_agent(
                        user_id, product_id, product_metadata
                    )
                case "youtube":
                    details = await self._handle_youtube_agent(
                        user_id, product_id, product_metadata
                    )
                case "lecture": 
                    details = await self._handle_lecture_agent(
                        user_id, product_id, product_metadata
                    )
                case "librarian":
                    details = await self._handle_librarian_agent(
                        user_id, product_id, product_metadata
                    )
                case "hr":
                    details = await self._handle_hr_agent(
                        user_id, product_id, product_metadata
                    )
                case "oleg":
                    details = await self._handle_oleg_agent(
                        user_id, 
                        product_id, 
                        product_metadata,
                        subscription_data
                    )
                case "elvira":
                    details = await self._handle_elvira_agent(
                        user_id, product_id, product_metadata
                    )
                case "budget":
                    details = await self._handle_budget_agent(
                        user_id, product_id, product_metadata
                    )
                case "recruiter":
                    details = await self._handle_recruiter_agent(
                        user_id, product_id, product_metadata
                    )
                case "calls":
                    details = await self._handle_calls_agent(
                        user_id, product_id, product_metadata
                    )
                case _:
                    print(f"Unhandled agent type: {agent_type}")
                    return

            # Create new subscription usage record
            usage = Usage(
                user_id=user_id,
                stripe_product_id=product_id,
                is_active=True,
                details=details,
            )
            self.db.add(usage)
            
            event_name = f"{agent_type.capitalize()} Trial Started" if subscription_data and subscription_data.get("trial_end") else f"{agent_type.capitalize()} Subscription Created"
            
            posthog.capture("stripe_service", event_name, {
                "user_id": user_id,
                "product_id": product_id,
                "details": details
            })

        except Exception as e:
            print(f"Error processing subscription: {str(e)}")
            raise

    async def handle_checkout_session_completed(self, event_data: dict):
        """Handle checkout.session.completed webhook."""
        try:
            session = event_data
            
            # Get customer
            customer_id = session.get("customer")
            if not customer_id:
                print("No customer ID in session, creating new customer")
                customer_details = session.get("customer_details")
                try:
                    # this will ZHELEZOBETONNO trigger customer.created event 
                    await stripe.Customer.create_async(email=customer_details["email"], name=customer_details["name"])
                except Exception as e:
                    print(f"Error creating new customer: {str(e)}")
                
            user = await self.db.execute(
                select(User).where(User.stripe_user_id == customer_id)
            )
            user = user.scalars().first()
            
            if not user:
                print(f"User not found for customer {customer_id}")
                return

            # Get subscription data if available
            subscription_id = session.get("subscription")
            subscription_data = None
            if subscription_id:
                subscription = await stripe.Subscription.retrieve_async(subscription_id)
                subscription_data = {
                    "trial_end": subscription.trial_end,
                    "status": subscription.status
                }

            # Get line items from session
            session_with_items = await stripe.checkout.Session.retrieve_async(
                session['id'],
                expand=['line_items']
            )
            
            line_items = session_with_items.line_items.data if session_with_items.line_items else []
            
            # Process each line item
            for item in line_items:
                try:
                    price_id = item.price.id
                    price = await stripe.Price.retrieve_async(price_id)
                    product = await stripe.Product.retrieve_async(price.product)
                    
                    if price.type == 'recurring':
                        await self._process_subscription(
                            user.id,
                            product.id,
                            product.metadata,
                            subscription_data
                        )
                    else:
                        await self._process_one_time_purchase(
                            user.id,
                            product.id,
                            product.metadata
                        )
                except Exception as e:
                    print(f"Error processing line item: {str(e)}")
                    continue

            await self.db.commit()
            print(f"Successfully processed checkout session for user {user.id}")
            
        except Exception as e:
            print(f"Error processing checkout session: {str(e)}")
            await self.db.rollback()
            raise

    async def handle_invoice_payment_succeeded(self, event_data: dict):
        """Handle invoice.payment_succeeded webhook for subscriptions."""
        try:
            invoice = event_data
            
            # Only process subscription invoices
            if not invoice.get("subscription"):
                print("Skipping non-subscription invoice")
                return
                
            # Skip processing if this is the first invoice for a new subscription
            # These are handled by checkout.session.completed
            if invoice.get("billing_reason") == "subscription_create":
                print("Skipping initial subscription invoice - handled by checkout session")
                return
            
            customer_id = invoice.get("customer")
            if not customer_id:
                print("No customer ID found in invoice")
                return

            user = await self.db.execute(
                select(User).where(User.stripe_user_id == customer_id)
            )
            user = user.scalars().first()

            if not user:
                print(f"User not found for Stripe customer {customer_id}")
                return

            lines = invoice.get("lines", {}).get("data", [])
            if not lines:
                print("No line items found in invoice")
                return

            for line in lines:
                try:
                    product_id = line["price"]["product"]
                    product_data = await stripe.Product.retrieve_async(product_id)
                    
                    await self._process_subscription(
                        user.id,
                        product_id,
                        product_data.metadata
                    )
                except Exception as e:
                    print(f"Error processing line item: {str(e)}")
                    continue

            await self.db.commit()
            print(f"Successfully processed subscription invoice for user {user.id}")

        except Exception as e:
            print(f"Error processing invoice payment: {str(e)}")
            await self.db.rollback()
            raise
