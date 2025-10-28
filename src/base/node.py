"""Simplified Node class for bot usage"""

from typing import Type
from src.base.state import State
import logging

logger = logging.getLogger(__name__)


class Node:
    """Base Node class for processing"""

    node_name = "base"

    def __init__(self, state: State = None):
        self.state = state or State()
        self.db = None  # Simplified - no database

    def run(self, *args, **kwargs):
        raise NotImplementedError("Node.run() must be implemented in a subclass")

    def run_node(self, node_cls: Type["Node"], *args, **kwargs):
        """Run another node"""
        node = node_cls(self.state)
        return node.run(*args, **kwargs)

    def log(self, message: str):
        """Simple logging"""
        print(f"[{self.node_name}] {message}")
        logger.info(f"[{self.node_name}] {message}")


def args_kwargs_to_dict(*args, **kwargs):
    """Helper function to convert args/kwargs to dict"""
    return {"args": args, "kwargs": kwargs}
