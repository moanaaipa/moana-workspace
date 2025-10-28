from langsmith import trace
from graphs.base.state import State
from graphs.base.node import Node, args_kwargs_to_dict
from core.config import config
from models import Message
import json
from datetime import datetime
import requests


def send_error_to_telegram(e: Exception):
    error_text = f"Invoke error: {e.__str__()}"
    print(error_text)
    bot_token = config.TELEGRAM_BOT_TOKEN

    if bot_token and config.ENVIRONMENT == 'production':
        channel_id = '-1002245698023'
        url = f'https://api.telegram.org/bot{bot_token}/sendMessage'
        payload = {
            'chat_id': channel_id,
            'text': error_text,
            'parse_mode': 'HTML',
            'disable_notification': True,
            'message_thread_id': 1399
        }
        requests.post(url, data=payload)


class Graph(Node):
    """
    Base class for all graphs
    """

    graph_version = "base"

    def __init__(self, state=None):
        self.state: State = state

    def run(self, *args, **kwargs):
        raise NotImplementedError("Method run is not implemented")

    @classmethod
    def invoke(cls, *args, **kwargs):

        graph = cls()

        graph.state = State()

        try:

            graph.state.redis_connect()
            graph.state.db_connect()
            graph.state.notifier_connect()

            with trace(
                name=graph.get_name(),
                run_type="chain",
                inputs=args_kwargs_to_dict(*args, **kwargs),
            ) as rt:

                graph_result = graph.run(*args, **kwargs)
            rt.end(outputs={"output": graph_result})
        except Exception as e:
            send_error_to_telegram(e)
            raise e
        finally:
            graph.db.commit()
            graph.state.redis_close()
            graph.state.db_close()
            graph.state.notifier_close()

        return graph_result

    def get_name(self):
        return self.graph_version


class AgentGraph(Graph):
    """
    Base graph for all agent graphs
    Take agent_id as keyword argument
    """

    graph_version = "agent_graph"

    @classmethod
    def invoke(cls, *args, **kwargs):
        if "agent_id" not in kwargs:
            raise ValueError("agent_id is required to run a workspace graph")

        graph = cls()

        graph.state = State()

        try:

            graph.state.redis_connect()
            graph.state.db_connect()
            graph.state.notifier_connect()
            graph.state.agent_connect(agent_id=kwargs.get("agent_id"))
            kwargs.pop("agent_id")

            with trace(
                name=graph.get_name(),
                run_type="chain",
                inputs=args_kwargs_to_dict(*args, **kwargs),
            ) as rt:

                graph_result = graph.run(*args, **kwargs)
            rt.end(outputs={"output": graph_result})
        except Exception as e:
            send_error_to_telegram(e)
            raise e
        finally:
            graph.db.commit()

            graph.state.redis_close()
            graph.state.db_close()
            graph.state.notifier_close()

        return graph_result

    def get_name(self):
        return f"{self.graph_version}_{self.state.agent.id}"


class WorkspaceGraph(Graph):
    """
    Base class for all workspace graphs
    Take workspace_id as keyword argument
    """

    graph_version = "workspace_graph"

    @classmethod
    def invoke(cls, *args, **kwargs):
        if "workspace_id" not in kwargs:
            raise ValueError("workspace_id is required to run a workspace graph")

        graph = cls()

        graph.state = State()

        try:

            graph.state.redis_connect()
            graph.state.db_connect()
            graph.state.notifier_connect()
            graph.state.workspace_connect(workspace_id=kwargs.get("workspace_id"))
            kwargs.pop("workspace_id")

            with trace(
                name=graph.get_name(),
                run_type="chain",
                inputs=args_kwargs_to_dict(*args, **kwargs),
            ) as rt:

                graph_result = graph.run(*args, **kwargs)
            rt.end(outputs={"output": graph_result})
        except Exception as e:
            send_error_to_telegram(e)
            raise e
        finally:
            graph.workspace.current_task_id = None
            graph.db.commit()

            graph.state.redis_close()
            graph.state.db_close()
            graph.state.notifier_close()

        return graph_result

    def get_name(self):
        return f"{self.graph_version}_{self.state.workspace.id}"
