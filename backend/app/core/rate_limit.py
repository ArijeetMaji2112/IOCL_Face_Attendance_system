from slowapi import Limiter
from slowapi.util import get_remote_address

# Initialize the Limiter
# We use the remote address as the key for rate limiting
limiter = Limiter(key_func=get_remote_address)

def rate_limit_exceeded_handler(request, exc):
    """
    Custom handler for RateLimitExceeded exception.
    """
    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=429,
        content={"detail": f"Rate limit exceeded: {exc.detail}"},
    )
