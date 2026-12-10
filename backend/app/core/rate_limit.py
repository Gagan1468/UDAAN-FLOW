from fastapi import status

from app.core.exceptions import AppError
from app.core.redis_store import get_redis


async def enforce_rate_limit(
    key: str,
    limit: int,
    window_seconds: int,
    error_message: str = "Too many requests. Please try again later.",
) -> None:
    redis = get_redis()
    current = await redis.incr(key)
    if current == 1:
        await redis.expire(key, window_seconds)
    if current > limit:
        raise AppError(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="RATE_LIMIT_EXCEEDED",
            message=error_message,
        )
