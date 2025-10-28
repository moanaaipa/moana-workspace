"""Simplified BaseParser without database dependencies"""

from src.base import AgentGraph


class BaseParser(AgentGraph):
    """Base parser class for file processing"""

    @classmethod
    def check(cls, file_bytes: bytes) -> bool:
        """Check if the file can be parsed by this parser"""
        return True

    @classmethod
    def get_content(cls, file_bytes: bytes) -> str:
        """
        Turn bytes to text content.
        This is the main method used by parsers.
        """
        return file_bytes.decode("utf-8")

    def run(self, file_bytes: bytes):
        """Parse the file content"""
        return self.get_content(file_bytes)
        
