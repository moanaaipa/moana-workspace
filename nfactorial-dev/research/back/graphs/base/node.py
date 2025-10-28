import io
from cryptography.hazmat.primitives import serialization
from langsmith import trace
from typing import Type
from sqlalchemy import create_engine, text, event, MetaData
from sqlalchemy import select
from sshtunnel import SSHTunnelForwarder
from graphs.base.state import State
from models import Message, Workspace
from core.config import config
import json
from datetime import datetime
import logging
import paramiko

logger = logging.getLogger(__name__)


class Node:

    node_name = "base"

    def __init__(self, state: State):
        self.state = state

    def run(self, *args, **kwargs):
        raise NotImplementedError("Node.run() must be implemented in a subclass")

    def run_node(self, node_cls: Type["Node"], *args, **kwargs):
        node = node_cls(self.state)
        with trace(
            name=node.node_name,
            run_type="chain",
            inputs=args_kwargs_to_dict(*args, **kwargs),
        ) as rt:
            run_results = node.run(*args, **kwargs)
            rt.end(outputs={"output": run_results})
        return run_results

    def log(self, message):
        logger.log(logging.INFO, message)
        with trace("Log", run_type="tool") as run:
            run.end(outputs={"result": message})

    @property
    def db(self):
        return self.state.db

    @property
    def notifier(self):
        return self.state.notifier

    @property
    def workspace(self):
        return self.state.workspace

    @property
    def agent(self):
        if self.state.agent:
            return self.state.agent
        if self.state.workspace:
            return self.state.workspace.agent
        return None

    @property
    def redis(self):
        return self.state.redis

    @property
    def context(self):
        return self.state.context

    def get_name(self):
        return self.node_name
      
    def reply_all(self, message, type="text", with_commit=True):
        # Refresh agent to get the latest state
        self.db.refresh(self.agent)

        # Get the workspaces associated with the agent
        workspaces = (
            self.db.execute(
                select(Workspace).filter_by(agent_id=self.agent.id)
            )
            .scalars()
            .all()
        )

        messages = []
        # Create and add all messages
        for workspace in workspaces:
            new_message = Message(
                workspace_id=workspace.id,
                created_at=datetime.now(),
                author="Assistant",
                content=message,
                type=type,
            )
            messages.append(new_message)
            self.db.add(new_message)

        # Commit once after adding all messages
        if with_commit:
            self.db.commit()

        # Notify for each workspace
        for msg in messages:
            payload = json.dumps({
                "action": "add",
                "item": "message",
                "object": msg.as_dict(),
            })
            self.notifier.notify(msg.workspace_id, payload)

        return messages

    def reply(self, message, type="text", with_commit=True):
        newMessage = Message(
            workspace_id=self.workspace.id,
            created_at=datetime.now(),
            author="Assistant",
            content=message,
            type=type,
        )

        self.db.add(newMessage)

        if with_commit:
            self.db.commit()

        self.notifier.notify(
            self.workspace.id,
            json.dumps(
                {
                    "action": "add",
                    "item": "message",
                    "object": newMessage.as_dict(),
                }
            ),
        )

        return newMessage


def args_kwargs_to_dict(*args, **kwargs):
    result = {}
    for i, arg in enumerate(args):
        result[i] = arg
    result.update(kwargs)
    return result


# {
#     "db_host": "rc1a-.mdb.yandexcloud.net",
#     "db_port": 6432,
#     "ssh_host": "51.250.11.170",
#     "ssh_password": "nfactorial2025",
#     "ssh_username": "nfactorial",
#     "connection_string": "postgresql://nfactorial:nfactorial2025@rc1a-ougc8znk03bni0gv.mdb.yandexcloud.net:6432/flowinsight"}