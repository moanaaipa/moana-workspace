from graphs.base import AgentGraph
from models.file import File


class BaseParser(AgentGraph):
    
    @classmethod
    def check(cls, file: File) -> bool:
        """
        This method should check if the file can be parsed by this parser.
        """
        return True

    @classmethod
    def get_content(cls, file_bytes: bytes) -> str:
        """
        This method should turn bytes to text content.
        Without using db or any other stateful operations.
        """
        return file_bytes.decode("utf-8")

    def run(self, file: File):
        """
        This method should parse the file content and save it to the file object.
        Any changes to the file object should be done in this method using self.state
        """
        name = file.file_name
        content = self.get_content(file.file_bytes)
        file.content = f"File name: {name}\n\n{content}"
        self.db.commit()
        
