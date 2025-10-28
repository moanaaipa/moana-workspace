from sqlalchemy import select
from models import Agent, Workspace
from database.session import SessionLocal
from core.config import config
from sqlalchemy.orm import Session
from api.notifier import Notifier
import redis

class State:

    def __init__(self):
        self.workspace: Workspace = None        
        self.db: Session = None
        self.redis: redis.Redis = None
        self.notifier: Notifier = None
        self.agent: Agent = None
        self.context: dict = {}

    def db_connect(self):
        if self.db:
            raise ValueError("Database connection already established")
        self.db = SessionLocal()

    def db_close(self):
        if self.db:
            self.db.close()
            self.db = None

    def redis_connect(self):
        if self.redis:
            raise ValueError("Redis connection already established")
        self.redis = redis.from_url(config.CELERY_BROKER_URL)

    def redis_close(self):
        if self.redis:
            self.redis.close()
            self.redis = None

    def notifier_connect(self):
        if self.notifier:
            raise ValueError("Notifier connection already established")
        self.notifier = Notifier()
    
    def notifier_close(self):
        if self.notifier:
            self.notifier.redis.close()
            self.notifier = None

    def workspace_connect(self, workspace_id):        
        
        self.workspace = self.db.execute(select(Workspace).filter_by(id=workspace_id)).scalars().first()

        if not self.workspace:
            raise ValueError("Workspace not found")

    def agent_connect(self, agent_id):

        self.agent = self.db.execute(select(Agent).filter_by(id=agent_id)).scalars().first()

        if not self.agent:
            raise ValueError("Agent not found")