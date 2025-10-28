from contextlib import contextmanager
import io

import paramiko
from sshtunnel import SSHTunnelForwarder
import tiktoken

from .sql_db import SQLDataRetriever
from models import Agent
from core.config import config

class StructuredDataRetriever(SQLDataRetriever):
    
    def __init__(self, agent: Agent):
        self.agent = agent
        pass
    
    
    def get_info(self):
        result = None

        configs = {
            "integration_name": "postgres",
            "creds": {
                "connection_string": config.BA_AI_DB_URL,
                "schema": f"schema_{self.agent.id}".replace("-", "_")
            },
            "external_connection": None,
        }

        with self.external_connection_context(configs):
            client = self.get_client(configs)
            result = client.get_info()

        return result

    def get_data(self, query) -> list:
        result = None

        configs = {
            "integration_name": "postgres",
            "creds": {
                "connection_string": config.BA_AI_DB_URL,
                "schema": f"schema_{self.agent.id}".replace("-", "_")
            },
            "external_connection": None,
        }

        client = self.get_client(configs)
        result = client.query(query)
        
        return result