import json
from graphs.base import AgentGraph
from models.file import File
from .base_parser import BaseParser
import csv


class CsvParser(BaseParser):
    
    def get_content(self, file_bytes: bytes) -> str:
        csv_reader = csv.DictReader(file_bytes.decode('utf-8-sig').splitlines())
        data = [row for row in csv_reader]
        
        json_content = json.dumps(data, indent=4, ensure_ascii=False)
        return json_content