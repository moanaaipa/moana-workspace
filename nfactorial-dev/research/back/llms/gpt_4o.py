from langchain_openai import ChatOpenAI, AzureChatOpenAI
from langchain_core.language_models.base import LanguageModelInput
import time

from core.config import config


class GPT_4o:
    """
    GPT-4o is a language model that combines Azure's GPT-4o with fallback to OpenAI's GPT-4o.
    Supports tools, structured output.
    """
    def __init__(
        self,
        temperature: float = 0.2,
        retries: list[int] = [5, 60, 300],
    ):
        self.retries = retries
        self.azure_gpt = AzureChatOpenAI(
            azure_deployment="gpt-4o",
            api_version="2024-08-01-preview",
            temperature=temperature,
            azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
            api_key=config.AZURE_OPENAI_API_KEY,
        )
        self.openai_gpt = ChatOpenAI(
            model="gpt-4o",
            temperature=temperature,
        )
    
    def get_num_tokens(self, text):
        try:
            return self.azure_gpt.get_num_tokens(text)
        except Exception as e:
            return self.openai_gpt.get_num_tokens(text)

    def get_num_tokens_from_messages(self, messages):
        try:
            return self.azure_gpt.get_num_tokens_from_messages(messages)
        except Exception as e:
            return self.openai_gpt.get_num_tokens_from_messages(messages)

    def with_structured_output(self, *args, **kwargs):
        new_llm = GPT_4o(
            retries=self.retries,
        )
        new_llm.azure_gpt = self.azure_gpt.with_structured_output(method="function_calling", *args, **kwargs)
        new_llm.openai_gpt = self.openai_gpt.with_structured_output(method="function_calling", *args, **kwargs)
        return new_llm

    
    def bind_tools(self, *args, **kwargs):
        new_llm = GPT_4o(
            retries=self.retries,
        )
        new_llm.azure_gpt = self.azure_gpt.bind_tools(*args, **kwargs)
        new_llm.openai_gpt = self.openai_gpt.bind_tools(*args, **kwargs)
        return new_llm
    
    def invoke(
        self,
        input: LanguageModelInput,
    ):
        result = None
        last_exception = None

        for retry in self.retries:
            try:
                try:
                    result = self.azure_gpt.invoke(input)
                except Exception as e:
                    result = self.openai_gpt.invoke(input)
            except Exception as e:
                last_exception = e
                time.sleep(retry)
            if result is not None:
                break

        if result is None:
            raise last_exception

        return result
