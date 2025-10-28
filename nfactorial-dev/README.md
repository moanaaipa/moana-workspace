# Frontend

## Installation

```bash
cd research/front && yarn
```

## Environment Setup

```bash
mv .env.example .env
```

Add your keys in the `.env` file, ensuring the required configurations are in place.

## Run Next.js Application

```bash
yarn dev
```

---

# Backend

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

## Environment Setup

```bash
mv .env.example .env
```

Add your keys in the `.env` file, ensuring the required configurations are in place.

---

## Webhooks Setup

### Set up ngrok

1. Go to the [ngrok website](https://ngrok.com/) and create an account.
2. In the ngrok dashboard, select **Domains** and choose **Create domain**.
3. Install ngrok and add your authentication token by following the installation guide.
4. Start a tunnel:

   ```bash
   ngrok http 8000
   ```

   Ensure the port matches the one where your FastAPI server is running.

5. Copy the forwarding URL from ngrok, e.g.:
   ```
   https://fawn-two-nominally.ngrok-free.app
   ```

---

### Create an Endpoint in the Clerk Dashboard

1. Go to the [Clerk dashboard](https://dashboard.clerk.com/apps) and navigate to **Webhooks**.
2. Click **Add Endpoint** and create a unique name for your endpoint.
3. Use your ngrok URL followed by `/api/webhooks/clerk` as the **Endpoint URL**:
   ```
   https://fawn-two-nominally.ngrok-free.app/api/webhooks/clerk
   ```
4. Select the **user.created** event to track user sign-ups.
5. Click **Create**.

#### Add Clerk Webhook Secret to Backend’s `.env`

1. Copy the **Signing Secret** from the Clerk dashboard.
2. Add it to the backend’s `.env` file:
   ```
   CLERK_WEBHOOK_SECRET=<your-signing-secret>
   ```

---

### Set Up Stripe Webhook Endpoint

1. Go to the [Stripe Dashboard](https://dashboard.stripe.com/) and log in.
2. Navigate to **Developers** > **Webhooks**.
3. Click **Add Endpoint** and provide a unique name for it.
4. Use your ngrok forwarding URL followed by `/api/webhooks/stripe` as the **Endpoint URL**:
   ```
   https://fawn-two-nominally.ngrok-free.app/api/webhooks/stripe
   ```
5. Select the following events:
   - `checkout.session.completed`
   - `product.created`
   - `product.updated`
   - `price.created`
   - `price.updated`
   - `customer.created`
   - `customer.updated`
   - `invoice.payment_succeeded`
6. Click **Add Endpoint**.

#### Add Stripe Webhook Secret to Backend’s `.env`

1. Copy the **Signing Secret** from Stripe.
2. Add it to the backend’s `.env` file:
   ```
   STRIPE_WEBHOOK_SECRET=<your-stripe-signing-secret>
   ```

---

### Create and Apply Migrations

1. **Generate a new migration:**

   ```bash
   alembic revision --autogenerate -m "Agent updated"
   ```

2. **Apply the Migration:**

   ```bash
   alembic upgrade head
   ```

3. **Rollback a Migration (if needed):**

   ```bash
   alembic downgrade -1
   ```

---

## Run FastAPI Application

```bash
uvicorn api.api:app --reload
```

## Run Celery Workers

```bash
celery --app tasks.celery_app worker --loglevel info --concurrency 4
```

How to run tasks manually:

```bash
celery --app tasks.celery_app shell

throw_error_task.delay()
```
