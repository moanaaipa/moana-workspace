"""Simplified Graph class for bot usage"""

from src.base.state import State
from src.base.node import Node, args_kwargs_to_dict
from typing import Type
import logging

logger = logging.getLogger(__name__)


class Graph:
    """Base Graph class for orchestrating nodes"""

    node_name = "base_graph"
    graph_version = "v1"

    def __init__(self, state: State = None):
        self.state = state or State()
        self.db = None  # Simplified - no database

    def run(self, *args, **kwargs):
        raise NotImplementedError("Graph.run() must be implemented in a subclass")

    def run_node(self, node_cls: Type[Node], *args, **kwargs):
        """Run a node"""
        node = node_cls(self.state)
        return node.run(*args, **kwargs)

    def log(self, message: str):
        """Simple logging"""
        print(f"[{self.node_name}] {message}")
        logger.info(f"[{self.node_name}] {message}")


class AgentGraph(Graph):
    """Agent graph for agent-specific processing"""
    pass


class WorkspaceGraph(Graph):
    """Workspace graph for workspace-specific processing"""
    pass
