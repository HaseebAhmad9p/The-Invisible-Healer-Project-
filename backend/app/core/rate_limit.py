"""
Rate limiting configuration using slowapi.
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

# Create limiter instance with IP-based rate limiting
limiter = Limiter(key_func=get_remote_address)

# Rate limit configurations
CHAT_RATE_LIMIT = "20/minute"  # Chat messages - stricter due to LLM costs
ADMIN_RATE_LIMIT = "60/minute"  # Admin operations
DEFAULT_RATE_LIMIT = "100/minute"  # General endpoints
