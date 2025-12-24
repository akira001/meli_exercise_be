import redis

from src.core.configs import settings


class RedisConfiguration:
    def __init__(self):
        self.redis_client = redis.Redis(
            host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=settings.REDIS_DB, decode_responses=True
        )

    def __getattr__(self, name):
        # Delegate any undefined method calls to the redis_client
        return getattr(self.redis_client, name)


redis_service = RedisConfiguration()
