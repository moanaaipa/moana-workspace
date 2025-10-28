from typing import Any
from models import Integration
import tiktoken


class IntegrationDataRetriever:

    def __init__(self, integration: Integration) -> None:
        self.integration = integration

    def get_data(self, query, *args, **kwargs) -> Any:
        raise NotImplementedError

    def get_data_as_text(self, query, token_limit=8192, *args, **kwargs) -> str:
        data = self.get_data(query, *args, **kwargs)
        text = str(data)
        encoding = tiktoken.encoding_for_model("gpt-4o")
        tokens = encoding.encode(text)
        if len(tokens) > token_limit:
            tokens = tokens[:token_limit]
            text = encoding.decode(tokens)
        return text
    
