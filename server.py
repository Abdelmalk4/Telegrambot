"""
FastAPI Server for Stripe Connect Integration.
Handles OAuth redirects and webhooks.
"""

import logging
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import RedirectResponse, HTMLResponse
import stripe
import uvicorn
import json
import asyncio
import httpx
from contextlib import asynccontextmanager
from decimal import Decimal


from config import settings as config_settings
from database.repository import repo
from database.models import PaymentCreate, PaymentStatus

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Stripe
stripe.api_key = config_settings.stripe_api_key

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan events."""
    logger.info("Web server starting up...")
    yield
    logger.info("Web server shutting down...")

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def root():
    """Health check."""
    return {"status": "ok", "service": "VIP Bot Payment Server"}

@app.get("/stripe/callback")
async def stripe_callback(code: str, state: str = None, error: str = None, error_description: str = None):
    """
    Handle Stripe Connect OAuth callback.
    Stripe redirects here with an authorization code.
    """
    if error:
        return HTMLResponse(content=f"""
        <html>
            <body style="font-family: sans-serif; text-align: center; padding: 50px;">
                <h1 style="color: #e74c3c;">Connection Failed</h1>
                <p>Error: {error}</p>
                <p>{error_description}</p>
            </body>
        </html>
        """)

    if not code:
        raise HTTPException(status_code=400, detail="Missing authorization code")

    try:
        # Debug Logging
        masked_key = stripe.api_key[:8] + "..." if stripe.api_key else "None"
        logger.info(f"Attempting to exchange code with API Key: {masked_key}")
        
        # 1. Exchange the authorization code for an access token/connected account ID
        response = stripe.OAuth.token(
            grant_type="authorization_code",
            code=code,
        )

        connected_account_id = response.get("stripe_user_id")
        
        if not connected_account_id:
             raise ValueError("No stripe_user_id in response")

        # 2. Store the connected account ID in admin settings
        # We store it as a system-wide setting since this is a single-client bot instance
        repo.update_setting("stripe_connect_account_id", connected_account_id)
        
        # Notify Admin via Telegram
        if state and state.startswith("admin_"):
            try:
                admin_id = state.split("_")[1]
                telegram_url = f"https://api.telegram.org/bot{config_settings.telegram_bot_token}/sendMessage"
                async with httpx.AsyncClient() as client:
                    await client.post(telegram_url, json={
                        "chat_id": admin_id,
                        "text": f"✅ **Stripe Account Connected!**\n\nYour account `{connected_account_id}` has been successfully linked.\nYou can now accept payments via Stripe.",
                        "parse_mode": "Markdown"
                    })
            except Exception as e:
                logger.error(f"Failed to notify admin: {e}")

        # 3. Success Page
        # 3. Success Page
        return HTMLResponse(content=f"""
        <html>
            <body style="font-family: sans-serif; text-align: center; padding: 50px;">
                <h1 style="color: #2ecc71;">Stripe Connected Successfully!</h1>
                <p>Account ID: <strong>{connected_account_id}</strong></p>
                <p>Your Telegram bot can now accept payments directly to your Stripe account.</p>
                <p>You can close this window.</p>
            </body>
        </html>
        """)

    except Exception as e:
        logger.error(f"Stripe OAuth error: {str(e)}")
        return HTMLResponse(content=f"""
        <html>
            <body style="font-family: sans-serif; text-align: center; padding: 50px;">
                <h1 style="color: #e74c3c;">Connection Error</h1>
                <p>An error occurred while connecting your account.</p>
                <p>{str(e)}</p>
            </body>
        </html>
        """)

@app.get("/stripe/success")
async def stripe_success(session_id: str):
    """
    Handle successful Stripe payment redirect.
    用户支付成功后跳转回这里。
    """
    return HTMLResponse(content="""
    <html>
        <body style="font-family: sans-serif; text-align: center; padding: 50px;">
            <h1 style="color: #2ecc71;">Payment Successful! 🎉</h1>
            <p>Thank you for your purchase.</p>
            <p>Your subscription has been activated.</p>
            <p>You can close this window and return to the Telegram bot.</p>
            <script>
                // Optional: Try to close the window automatically
                setTimeout(function() { window.close(); }, 3000);
            </script>
        </body>
    </html>
    """)

@app.get("/stripe/cancel")
async def stripe_cancel():
    """
    Handle cancelled Stripe payment redirect.
    """
    return HTMLResponse(content="""
    <html>
        <body style="font-family: sans-serif; text-align: center; padding: 50px;">
            <h1 style="color: #e74c3c;">Payment Cancelled</h1>
            <p>You have cancelled the payment.</p>
            <p>You can close this window and try again if you wish.</p>
        </body>
    </html>
    """)

@app.post("/stripe/webhook")
async def stripe_webhook(request: Request):
    """
    Handle incoming Stripe webhooks for connected accounts.
    """
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    try:
        # We might need to verify signature differently for connected accounts 
        # or use the Connect Webhook Secret
        # For now, basic signature verification
        webhook_secret = config_settings.stripe_webhook_secret
        if webhook_secret:
            event = stripe.Webhook.construct_event(
                payload, sig_header, webhook_secret
            )
        else:
            # If no secret configured (dev mode), trust the event from construct_event 
            # implies we skip sig check OR we just parse it. 
            # Better safe approach for dev: verify if secret exists, else parse raw if needed.
            # But construct_event REQUIRES a secret. 
            # Fallback: Just parse the JSON if no secret (INSECURE - TEST ONLY)
            logger.warning("STRIPE_WEBHOOK_SECRET not set. Skipping signature verification.")
            event = json.loads(payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError as e:
        raise HTTPException(status_code=400, detail="Invalid signature")

    # Handle specific events (e.g., checkout.session.completed)
    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        
        # Extract metadata

        user_id = session.get("metadata", {}).get("user_id")
        plan_id = session.get("metadata", {}).get("plan_id")
        
        if not user_id or not plan_id:
            logger.error(f"Missing metadata in webhook: {session.get('id')}")
            return {"status": "error", "message": "Missing metadata"}
            
        try:
            user_id = int(user_id)
            plan_id = int(plan_id)
            amount_paid = float(session.get("amount_total", 0)) / 100.0
            
            # 1. Get/Create Subscriber
            # We use get_or_create to ensure we have a record even if they haven't started bot properly
            # (Though paying via bot link implies they exist)
            subscriber = repo.get_subscriber_by_user_id(user_id)
            if not subscriber:
                subscriber = repo.get_or_create_subscriber(user_id)
                
            # 2. Get Plan
            plan = repo.get_plan_by_id(plan_id)
            if not plan:
                logger.error(f"Plan not found: {plan_id}")
                return {"status": "error", "message": "Plan not found"}
                
            # 3. Create Payment Record (Approved)
            payment = repo.create_payment(PaymentCreate(
                subscriber_id=subscriber.id,
                plan_id=plan.id,
                plan_snapshot=plan.to_snapshot(),
                amount_expected=plan.price,
                currency=plan.currency,
                amount_paid=Decimal(str(amount_paid)),
                payment_method="stripe_connect",
                transaction_id=session.get("id"), # Stripe Session ID
                status=PaymentStatus.APPROVED.value, # Auto-approved
                reviewed_by=0, # System
                notes=f"Stripe Checkout: {session.get('payment_intent')}"
            ))
            
            # 4. Activate Subscription
            repo.activate_subscription(subscriber.id, plan)
            
            # 5. Notify User via Telegram
            telegram_url = f"https://api.telegram.org/bot{config_settings.telegram_bot_token}/sendMessage"
            async with httpx.AsyncClient() as client:
                await client.post(telegram_url, json={
                    "chat_id": user_id,
                    "text": (
                        f"🎉 **Payment Successful!**\n\n"
                        f"Your subscription to **{plan.name}** has been activated.\n"
                        f"You now have access for {plan.duration_days} days.\n\n"
                        f"Use /status to check your subscription."
                    ),
                    "parse_mode": "Markdown"
                })
                
            logger.info(f"Successfully processed Stripe payment for user {user_id}")
            
        except Exception as e:
            logger.error(f"Error processing webhook business logic: {e}")
            return {"status": "error", "message": str(e)}

    return {"status": "success"}

def start_server():
    """Run the server."""
    port = 8000
    logger.info(f"Starting server on port {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)

if __name__ == "__main__":
    start_server()
