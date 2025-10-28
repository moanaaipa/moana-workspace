import asyncio
import ssl
import redis
import redis.asyncio as aioredis
from core.config import config


class AsyncNotifier:
    def __init__(self):
        self.redis = aioredis.from_url(config.CELERY_BROKER_URL)

    async def subscribe(self, workspace_id):
        pubsub = self.redis.pubsub()
        await pubsub.subscribe(workspace_id)
        try:
            while True:
                message = await pubsub.get_message(ignore_subscribe_messages=True)
                if message and message['type'] == 'message':
                    yield message['data'].decode('utf-8')  # Decode bytes to string
                await asyncio.sleep(0.01)  # Sleep briefly to yield control
        except asyncio.CancelledError:
            await pubsub.unsubscribe(workspace_id)

    async def notify(self, workspace_id, message):
        await self.redis.publish(workspace_id, message)


# TODO refactor to use redis from state
class Notifier:
    def __init__(self):
        self.redis = redis.from_url(config.CELERY_BROKER_URL)

    def subscribe(self, workspace_id):
        raise NotImplementedError

    def notify(self, workspace_id, message):
        self.redis.publish(workspace_id, message)


def get_async_notifier():
    return AsyncNotifier()
