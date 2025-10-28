
from typing import Any


class BaseClient:
    
    def __init__(self, configs) -> None:
        self.configs = configs
        
    def query(self, query) -> Any:
        raise NotImplementedError   
    
    def get_info(self):
        raise NotImplementedError