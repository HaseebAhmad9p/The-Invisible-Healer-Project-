# Pillar 5: Payments Problems & Solutions

**Source:** MASTER-PROJECT-ANALYSIS.md Section 3.5

---

## Current State

No payment system implemented.

---

## Options Analysis

| Provider | Pros | Cons | Best For |
|----------|------|------|----------|
| **Stripe** | Best docs, largest ecosystem | 2.9% + $0.30 | General SaaS |
| **Paddle** | Handles taxes/VAT | Higher fees | Global sales |
| **LemonSqueezy** | Simple, good for indie | Less features | Solo devs |
| **Supabase + Stripe** | Native integration | Limited | Supabase users |

---

## Recommendation: Stripe

**Why:**
- Most tutorials/examples available
- Handles subscriptions natively
- Webhook support is excellent
- You can switch to Paddle later if needed

---

## Implementation Plan

### Phase 1: Setup (1 day)

```
├── Create Stripe account
├── Add stripe-python to requirements
├── Create /api/v1/payments router
└── Implement webhook endpoint
```

### Phase 2: Subscription Flow (3 days)

```
├── Create checkout session endpoint
├── Handle subscription.created webhook
├── Handle subscription.cancelled webhook
└── Add subscription_status to users table
```

### Phase 3: Access Control (2 days)

```
├── Create middleware to check subscription
├── Add usage limits for free tier
└── Implement upgrade prompts in frontend
```

---

## Code Examples

### Create Checkout Session

```python
# backend/app/api/v1/payments.py
import stripe
from fastapi import APIRouter, Depends

router = APIRouter(prefix="/payments")

@router.post("/create-checkout")
async def create_checkout(user = Depends(get_current_user)):
    session = stripe.checkout.Session.create(
        customer_email=user.email,
        line_items=[{
            'price': 'price_xxx',  # Your Stripe price ID
            'quantity': 1,
        }],
        mode='subscription',
        success_url='https://yourapp.com/success',
        cancel_url='https://yourapp.com/cancel',
    )
    return {"url": session.url}
```

### Webhook Handler

```python
@router.post("/webhook")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig_header = request.headers.get('stripe-signature')

    event = stripe.Webhook.construct_event(
        payload, sig_header, WEBHOOK_SECRET
    )

    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        # Update user subscription status

    return {"received": True}
```

---

## Action Items

| Task | Effort | Priority |
|------|--------|----------|
| Create Stripe account | 30 min | MEDIUM |
| Implement checkout flow | 1-2 days | MEDIUM |
| Add webhook handling | 1 day | MEDIUM |
| Add subscription checks | 1 day | MEDIUM |
