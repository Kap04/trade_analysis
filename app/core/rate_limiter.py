from datetime import datetime, timedelta
from typing import Dict, List
from fastapi import HTTPException, status, Depends
import os
from dotenv import load_dotenv
from app.core.auth import get_current_user

load_dotenv()

# Configuration
RATE_LIMIT_REQUESTS = int(os.getenv("RATE_LIMIT_REQUESTS", "10"))
RATE_LIMIT_PERIOD = int(os.getenv("RATE_LIMIT_PERIOD", "3600"))  # in seconds


class TokenBucket:
    """Token bucket rate limiter implementation."""
    
    def __init__(self, capacity: int, refill_rate: float):
        """
        Initialize token bucket.
        
        Args:
            capacity: Maximum number of tokens in the bucket
            refill_rate: Number of tokens added per second
        """
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = capacity
        self.last_refill = datetime.utcnow()
    
    def _refill(self):
        """Refill tokens based on time elapsed."""
        now = datetime.utcnow()
        time_passed = (now - self.last_refill).total_seconds()
        tokens_to_add = time_passed * self.refill_rate
        
        self.tokens = min(self.capacity, self.tokens + tokens_to_add)
        self.last_refill = now
    
    def consume(self, tokens: int = 1) -> bool:
        """
        Try to consume tokens from the bucket.
        
        Args:
            tokens: Number of tokens to consume
            
        Returns:
            True if tokens were consumed, False otherwise
        """
        self._refill()
        
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False
    
    def get_available_tokens(self) -> float:
        """Get the current number of available tokens."""
        self._refill()
        return self.tokens


class RateLimiter:
    """Rate limiter using token bucket algorithm."""
    
    def __init__(self):
        """Initialize rate limiter with in-memory storage."""
        self.buckets: Dict[str, TokenBucket] = {}
        self.requests_log: Dict[str, List[datetime]] = {}
    
    def check_rate_limit(self, user_id: str) -> bool:
        """
        Check if a user has exceeded their rate limit.
        
        Args:
            user_id: Unique identifier for the user
            
        Returns:
            True if request is allowed, False otherwise
        """
        # Create bucket if it doesn't exist
        if user_id not in self.buckets:
            # Refill rate: capacity / period (in seconds)
            refill_rate = RATE_LIMIT_REQUESTS / RATE_LIMIT_PERIOD
            self.buckets[user_id] = TokenBucket(
                capacity=RATE_LIMIT_REQUESTS,
                refill_rate=refill_rate
            )
        
        bucket = self.buckets[user_id]
        return bucket.consume(1)
    
    def get_user_stats(self, user_id: str) -> dict:
        """
        Get rate limit statistics for a user.
        
        Args:
            user_id: Unique identifier for the user
            
        Returns:
            Dictionary with rate limit stats
        """
        if user_id not in self.buckets:
            return {
                "requests_remaining": RATE_LIMIT_REQUESTS,
                "requests_limit": RATE_LIMIT_REQUESTS,
                "period_seconds": RATE_LIMIT_PERIOD
            }
        
        bucket = self.buckets[user_id]
        available = int(bucket.get_available_tokens())
        
        return {
            "requests_remaining": available,
            "requests_limit": RATE_LIMIT_REQUESTS,
            "period_seconds": RATE_LIMIT_PERIOD
        }
    
    def log_request(self, user_id: str):
        """Log a request for analytics."""
        if user_id not in self.requests_log:
            self.requests_log[user_id] = []
        
        # Clean old logs (older than rate limit period)
        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=RATE_LIMIT_PERIOD)
        self.requests_log[user_id] = [
            ts for ts in self.requests_log[user_id] if ts > cutoff
        ]
        
        # Add current request
        self.requests_log[user_id].append(now)


# Global rate limiter instance
rate_limiter = RateLimiter()


async def check_rate_limit_dependency(user: dict = Depends(get_current_user)) -> dict:
    """
    FastAPI dependency to check rate limits.
    
    Args:
        user: Current authenticated user
        
    Returns:
        User object if rate limit check passes
        
    Raises:
        HTTPException: If rate limit is exceeded
    """
    user_id = user["username"]
    
    if not rate_limiter.check_rate_limit(user_id):
        stats = rate_limiter.get_user_stats(user_id)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "Rate limit exceeded",
                "message": f"You have exceeded the rate limit of {RATE_LIMIT_REQUESTS} requests per {RATE_LIMIT_PERIOD} seconds",
                "retry_after": RATE_LIMIT_PERIOD,
                "stats": stats
            }
        )
    
    # Log the request
    rate_limiter.log_request(user_id)
    
    return user
